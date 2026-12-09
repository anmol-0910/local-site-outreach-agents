import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "")
DB_NAME = os.getenv("DB_NAME", "local_outreach_agents")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
PLACES_API_KEY = os.getenv("PLACES_API_KEY", "")

MIN_RATING = float(os.getenv("MIN_RATING", "4.2"))
MIN_REVIEWS = int(os.getenv("MIN_REVIEWS", "15"))
STALE_HOURS = int(os.getenv("STALE_HOURS", "72"))

DEMO_MATCHES = {
    "healthcare": "https://shreeshivayhospital.vercel.app/",
    "logistics": "https://micro-warehouse-platform.vercel.app/",
    "childcare": "https://childcare-platform-24x7-aq69.vercel.app/",
    "default": "https://client-a2-squr.vercel.app/",
}