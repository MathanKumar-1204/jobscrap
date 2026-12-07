"""MongoDB connection (lazy, so the API still serves searches if the database is unreachable)."""
import os
from datetime import datetime, timezone

from pymongo import ASCENDING, DESCENDING, MongoClient

_client = None
_db = None
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "1800"))


def get_db():
    global _client, _db
    if _db is not None:
        return _db
    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not set")
    _client = MongoClient(uri, serverSelectionTimeoutMS=8000, appname="jobfinder")
    # Own database by default: the cluster's other databases belong to other apps.
    db = _client[os.getenv("MONGODB_DB", "jobfinder")]
    db.users.create_index("email", unique=True)
    db.saved_jobs.create_index([("user_id", ASCENDING), ("job.id", ASCENDING)], unique=True)
    db.searches.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.search_cache.create_index("created_at", expireAfterSeconds=CACHE_TTL_SECONDS)
    db.search_cache.create_index("key", unique=True)
    _db = db
    return _db


def now():
    return datetime.now(timezone.utc)
