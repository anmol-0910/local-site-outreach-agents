from datetime import datetime, timedelta, timezone
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError
from config import DB_NAME, MONGO_URI, STALE_HOURS

if not MONGO_URI or "<db_password>" in MONGO_URI or "<password>" in MONGO_URI:
    raise ValueError("Set a valid MONGO_URI in backend/.env before connecting.")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=8000)
db = client[DB_NAME]
leads_col = db["local_leads"]


def init_indexes() -> None:
    leads_col.create_index([("place_id", ASCENDING)], unique=True)
    leads_col.create_index([("status", ASCENDING), ("updated_at", ASCENDING)])


def expire_unanswered_leads() -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=STALE_HOURS)
    try:
        result = leads_col.update_many(
            {"status": "CONTACTED", "contacted_at": {"$lte": cutoff}},
            {"$set": {"status": "NO_RESPONSE", "updated_at": datetime.now(timezone.utc)}},
        )
        return result.modified_count
    except PyMongoError:
        return 0