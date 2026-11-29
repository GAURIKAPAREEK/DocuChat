from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING
from app.core.config import settings
from app.core.logger import logger

_client = None

def get_db():
    global _client
    if _client is None:
        _client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
    return _client[settings.MONGODB_DB_NAME]

def init_indexes():
    try:
        get_db().messages.create_index([("session_id", ASCENDING), ("created_at", ASCENDING)])
        logger.info("MongoDB connected and indexes ready.")
    except Exception as e:
        logger.error(f"MongoDB init failed: {e}")

def save_message(session_id: str, role: str, content: str, sources: list = None):
    """Chat kabhi na tute, isliye Mongo fail ho to sirf log karte hain."""
    try:
        get_db().messages.insert_one({
            "session_id": session_id,
            "role": role,
            "content": content,
            "sources": sources or [],
            "created_at": datetime.now(timezone.utc),
        })
    except Exception as e:
        logger.error(f"Failed to save message: {e}")

def get_history(session_id: str, limit: int = 100) -> list:
    try:
        cursor = get_db().messages.find(
            {"session_id": session_id}, {"_id": 0}
        ).sort("created_at", ASCENDING).limit(limit)
        return list(cursor)
    except Exception as e:
        logger.error(f"Failed to fetch history: {e}")
        return []

def clear_history(session_id: str):
    try:
        get_db().messages.delete_many({"session_id": session_id})
    except Exception as e:
        logger.error(f"Failed to clear history: {e}")