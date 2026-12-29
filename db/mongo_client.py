from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection

from config.settings import get_settings


def get_mongo_collection(collection_name: str = "call_logs") -> Collection:
    """Return a MongoDB collection using configured connection settings."""
    settings = get_settings()
    if not settings.mongo_url:
        raise ValueError("Missing MONGO_URL in .env file.")
    client = MongoClient(settings.mongo_url, serverSelectionTimeoutMS=5000)
    db = client[settings.mongo_db_name]
    return db[collection_name]


def save_call_log(log_doc: dict[str, Any]) -> str:
    """Insert a call transcript, extracted JSON, and decision log into MongoDB."""
    collection = get_mongo_collection()
    result = collection.insert_one(log_doc)
    return str(result.inserted_id)


def get_human_handoff_cases() -> list[dict[str, Any]]:
    """Query MongoDB for all calls escalated to a human operator."""
    collection = get_mongo_collection()
    cursor = collection.find(
        {"needs_human": True},
        {"visit_id": 1, "customer_id": 1, "decision_reason": 1, "timestamp": 1, "_id": 0},
    )
    return list(cursor)


def clear_call_logs() -> None:
    """Delete all documents in call_logs before a fresh test run."""
    get_mongo_collection().delete_many({})

