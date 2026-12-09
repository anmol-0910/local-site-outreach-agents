import time
from datetime import datetime, timezone
import httpx
from pymongo.errors import DuplicateKeyError
from db.mongo import leads_col

# (city_name, viewbox: "west,north,east,south")
CITY_VIEWBOXES = {
    "raipur": ("Raipur", "81.52,21.35,81.75,21.15"),
    "bilaspur": ("Bilaspur", "82.08,22.16,82.22,22.00"),
    "durg": ("Durg", "81.24,21.23,81.33,21.15"),
    "bhilai": ("Bhilai", "81.32,21.25,81.46,21.16"),
}

DEFAULT_SEARCH_TERMS = [
    ("gym", "Raipur"),
    ("salon", "Raipur"),
    ("restaurant", "Raipur"),
    ("hotel", "Raipur"),
    ("warehouse", "Raipur"),
    ("hospital", "Raipur"),
    ("school", "Bilaspur"),
    ("restaurant", "Bilaspur"),
    ("hospital", "Bilaspur"),
    ("gym", "Bhilai"),
]

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "LocalSiteOutreachAgent/1.0 (anmoltiwari969@gmail.com)"}


def search_nominatim_bounded(term: str, city: str, limit: int = 20) -> list[dict]:
    city_key = city.strip().lower()
    params = {
        "q": f"{term}, {city}",
        "format": "jsonv2",
        "addressdetails": 1,
        "extratags": 1,
        "limit": limit,
    }
    if city_key in CITY_VIEWBOXES:
        _, viewbox = CITY_VIEWBOXES[city_key]
        params["viewbox"] = viewbox
        params["bounded"] = 1

    with httpx.Client(timeout=20.0, headers=HEADERS) as client:
        resp = client.get(NOMINATIM_URL, params=params)
        resp.raise_for_status()
        return resp.json()


def map_category(item: dict, term: str) -> str:
    extratags = item.get("extratags") or {}
    combined = (
        f"{item.get('name', '')} {item.get('type', '')} {item.get('class', '')} "
        f"{extratags.get('amenity', '')} {extratags.get('shop', '')} {term}"
    ).lower()

    if any(k in combined for k in ["clinic", "hospital", "doctor", "dentist", "pharmacy", "health", "physio"]):
        return "healthcare"
    if any(k in combined for k in ["warehouse", "storage", "logistics", "cold", "transport"]):
        return "logistics"
    if any(k in combined for k in ["childcare", "kindergarten", "daycare", "preschool", "creche", "school", "coaching"]):
        return "childcare"
    return "default"


def parse_custom_query(custom_query: str) -> list[tuple[str, str]]:
    q = custom_query.strip()
    if " in " in q.lower():
        parts = q.lower().split(" in ", 1)
        return [(parts[0].strip(), parts[1].strip().title())]
    return [(q, "Raipur")]


def run_scout_cycle(custom_query: str | None = None) -> int:
    inserted = 0
    now = datetime.now(timezone.utc)
    pairs = parse_custom_query(custom_query) if custom_query and custom_query.strip() else DEFAULT_SEARCH_TERMS

    for term, city in pairs:
        try:
            results = search_nominatim_bounded(term, city)
        except Exception:
            continue

        for item in results:
            extratags = item.get("extratags") or {}

            if extratags.get("website") or extratags.get("contact:website") or extratags.get("url"):
                continue

            if item.get("class") in {"boundary", "highway", "railway", "waterway", "natural", "place"}:
                continue

            name = (item.get("name") or "").strip()
            if not name or name.lower() == city.lower():
                continue

            osm_id = f"nom_{item.get('osm_type', 'node')}_{item.get('osm_id')}"
            phone = extratags.get("phone") or extratags.get("contact:phone") or extratags.get("mobile")

            doc = {
                "place_id": osm_id,
                "business_name": name,
                "category": map_category(item, term),
                "address": item.get("display_name", city),
                "phone": phone,
                "rating": 4.5,
                "review_count": 20,
                "status": "DISCOVERED",
                "created_at": now,
                "updated_at": now,
            }

            try:
                leads_col.insert_one(doc)
                inserted += 1
            except DuplicateKeyError:
                continue

        time.sleep(1.1)

    return inserted