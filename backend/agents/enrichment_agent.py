import time
from datetime import datetime, timezone
import httpx
from agents.outreach_agent import prepare_outreach_for_lead
from agents.qualifier_agent import normalize_indian_phone
from db.mongo import leads_col

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def fetch_osm_node_phone(place_id: str) -> str | None:
    # place_id format: nom_node_123456 or nom_way_123456
    parts = place_id.split("_")
    if len(parts) != 3 or parts[0] != "nom":
        return None

    osm_type, osm_id = parts[1], parts[2]
    if osm_type not in {"node", "way", "relation"} or not osm_id.isdigit():
        return None

    query = f"[out:json][timeout:15];{osm_type}({osm_id});out tags;"
    try:
        with httpx.Client(timeout=15.0) as client:
            resp = client.post(OVERPASS_URL, data={"data": query})
            resp.raise_for_status()
            elements = resp.json().get("elements", [])
    except Exception:
        return None

    if not elements:
        return None

    tags = elements[0].get("tags", {})
    for key in ("contact:whatsapp", "contact:mobile", "phone:mobile", "contact:phone", "phone", "mobile"):
        if tags.get(key):
            return tags[key]
    return None


def run_enrichment_cycle(limit: int = 20) -> int:
    enriched = 0
    cursor = leads_col.find({"status": "NEEDS_PHONE"}).limit(limit)

    for lead in cursor:
        found_phone = fetch_osm_node_phone(lead.get("place_id", ""))
        if found_phone:
            phone_digits = normalize_indian_phone(found_phone)
            if phone_digits:
                lead_with_phone = {
                    **lead,
                    "phone": found_phone,
                    "wa_phone": phone_digits,
                }
                outreach_fields = prepare_outreach_for_lead(lead_with_phone)
                outreach_fields["phone"] = found_phone
                outreach_fields["phone_source"] = "osm_overpass"
                outreach_fields["updated_at"] = datetime.now(timezone.utc)

                leads_col.update_one(
                    {"_id": lead["_id"]},
                    {"$set": outreach_fields},
                )
                enriched += 1

        time.sleep(0.6)

    return enriched