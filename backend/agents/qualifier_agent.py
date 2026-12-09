import re
from datetime import datetime, timezone
from urllib.parse import quote
import httpx
from config import GEMINI_API_KEY
from db.mongo import leads_col

DEMO_CATALOG = {
    "healthcare": {
        "demo_name": "Shree Shivay Hospital",
        "demo_url": "https://shreeshivayhospital.vercel.app/",
        "value_angle": "online appointment booking, doctor profiles, and mobile-first patient trust",
    },
    "logistics": {
        "demo_name": "MicroStore Hub",
        "demo_url": "https://micro-warehouse-platform.vercel.app/",
        "value_angle": "live storage capacity showcase, map discovery, and instant B2B booking inquiries",
    },
    "childcare": {
        "demo_name": "Little Steps 24x7 Childcare",
        "demo_url": "https://childcare-platform-24x7-aq69.vercel.app/",
        "value_angle": "parent trust, facility highlights, and direct tour/slot booking",
    },
    "default": {
        "demo_name": "Custom Business Web App",
        "demo_url": "https://client-a2-squr.vercel.app/",
        "value_angle": "fast Google-ready local presence with direct WhatsApp lead capture",
    },
}


def normalize_indian_phone(raw_phone: str | None) -> str | None:
    if not raw_phone:
        return None
    digits = re.sub(r"\D", "", raw_phone)
    if len(digits) == 10:
        return f"91{digits}"
    if len(digits) == 11 and digits.startswith("0"):
        return f"91{digits[1:]}"
    if len(digits) >= 11:
        return digits
    return None


def build_wa_link(phone_digits: str | None, message: str) -> str | None:
    if not phone_digits:
        return None
    return f"https://wa.me/{phone_digits}?text={quote(message)}"


def generate_pitch_with_gemini(business_name: str, category: str, address: str, demo: dict) -> str | None:
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key":
        return None

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    prompt = (
        f"Write a short, friendly, non-spammy WhatsApp outreach message (under 65 words) from Anmol Tiwari, "
        f"a full-stack web developer, to '{business_name}' ({category}) located at '{address}'. "
        f"Mention that they have strong local presence but no dedicated website yet, and share this live reference "
        f"project built by Anmol: {demo['demo_name']} ({demo['demo_url']}) highlighting {demo['value_angle']}. "
        f"End with a low-pressure question asking if they'd like a quick preview mockup for {business_name}. "
        f"Output ONLY the message text."
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            candidates = resp.json().get("candidates", [])
            text = candidates[0]["content"]["parts"][0]["text"].strip()
            return text
    except Exception:
        return None


def fallback_pitch(business_name: str, demo: dict) -> str:
    return (
        f"Hi {business_name} team! I'm Anmol, a full-stack web developer. "
        f"I noticed you don't have a dedicated website yet for {demo['value_angle']}. "
        f"I recently built a similar live platform ({demo['demo_name']}): {demo['demo_url']} — "
        f"would you like me to put together a quick homepage preview for {business_name}?"
    )


def run_qualifier_cycle(limit: int = 25) -> int:
    qualified_count = 0
    now = datetime.now(timezone.utc)
    cursor = leads_col.find({"status": "DISCOVERED"}).limit(limit)

    for lead in cursor:
        category = lead.get("category", "default")
        demo = DEMO_CATALOG.get(category, DEMO_CATALOG["default"])
        business_name = lead.get("business_name", "your business")
        address = lead.get("address", "")

        pitch = generate_pitch_with_gemini(business_name, category, address, demo)
        if not pitch:
            pitch = fallback_pitch(business_name, demo)

        phone_digits = normalize_indian_phone(lead.get("phone"))
        wa_link = build_wa_link(phone_digits, pitch)
        next_status = "QUALIFIED" if wa_link else "NEEDS_PHONE"

        leads_col.update_one(
            {"_id": lead["_id"]},
            {
                "$set": {
                    "matched_demo_name": demo["demo_name"],
                    "matched_demo_url": demo["demo_url"],
                    "pitch_message": pitch,
                    "wa_phone": phone_digits,
                    "wa_link": wa_link,
                    "status": next_status,
                    "updated_at": now,
                }
            },
        )
        qualified_count += 1

    return qualified_count