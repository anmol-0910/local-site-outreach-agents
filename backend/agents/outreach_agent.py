from datetime import datetime, timezone
from urllib.parse import quote
from bson import ObjectId
from agents.qualifier_agent import DEMO_CATALOG, fallback_pitch, normalize_indian_phone
from db.mongo import leads_col

ALLOWED_STATUSES = {
    "DISCOVERED",
    "NEEDS_PHONE",
    "QUALIFIED",
    "CONTACTED",
    "REPLIED",
    "WON",
    "NO_RESPONSE",
    "ARCHIVED",
}


def build_whatsapp_url(phone_digits: str, message: str) -> str:
    return f"https://wa.me/{phone_digits}?text={quote(message)}"


def prepare_outreach_for_lead(lead: dict, custom_pitch: str | None = None) -> dict:
    category = lead.get("category", "default")
    demo = DEMO_CATALOG.get(category, DEMO_CATALOG["default"])
    business_name = lead.get("business_name", "your business")

    pitch = (custom_pitch or lead.get("pitch_message") or "").strip()
    if not pitch:
        pitch = fallback_pitch(business_name, demo)

    phone_digits = lead.get("wa_phone") or normalize_indian_phone(lead.get("phone"))
    wa_link = build_whatsapp_url(phone_digits, pitch) if phone_digits else None
    next_status = "QUALIFIED" if wa_link else "NEEDS_PHONE"

    return {
        "matched_demo_name": demo["demo_name"],
        "matched_demo_url": demo["demo_url"],
        "pitch_message": pitch,
        "wa_phone": phone_digits,
        "wa_link": wa_link,
        "status": next_status,
        "updated_at": datetime.now(timezone.utc),
    }


def refresh_outreach_queue(limit: int = 50) -> int:
    updated = 0
    cursor = leads_col.find({"status": {"$in": ["QUALIFIED", "NEEDS_PHONE"]}}).limit(limit)
    for lead in cursor:
        fields = prepare_outreach_for_lead(lead)
        leads_col.update_one({"_id": lead["_id"]}, {"$set": fields})
        updated += 1
    return updated


def record_outreach_action(lead_id: str, status: str, custom_pitch: str | None = None) -> dict | None:
    if not ObjectId.is_valid(lead_id):
        return None

    normalized_status = status.upper()
    if normalized_status not in ALLOWED_STATUSES:
        raise ValueError(f"Unsupported status: {status}")

    lead = leads_col.find_one({"_id": ObjectId(lead_id)})
    if not lead:
        return None

    now = datetime.now(timezone.utc)
    update_fields: dict = {"status": normalized_status, "updated_at": now}

    if custom_pitch is not None:
        cleaned = custom_pitch.strip()
        if cleaned:
            update_fields["pitch_message"] = cleaned
            phone_digits = lead.get("wa_phone") or normalize_indian_phone(lead.get("phone"))
            if phone_digits:
                update_fields["wa_link"] = build_whatsapp_url(phone_digits, cleaned)

    if normalized_status == "CONTACTED":
        update_fields["contacted_at"] = now

    leads_col.update_one({"_id": ObjectId(lead_id)}, {"$set": update_fields})
    return leads_col.find_one({"_id": ObjectId(lead_id)})