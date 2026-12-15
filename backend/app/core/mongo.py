"""MongoDB client helper for storing CSV upload audit logs."""

from datetime import datetime, timezone
from typing import Any

from pymongo import MongoClient
from pymongo.collection import Collection

from app.core.config import get_settings

_client: MongoClient | None = None


def get_upload_logs_collection() -> Collection:
    """Return the MongoDB `upload_logs` collection."""
    global _client
    settings = get_settings()
    if _client is None:
        _client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000)
    db = _client[settings.mongo_db]
    return db["upload_logs"]


def log_upload_event(
    filename: str,
    row_count: int,
    status: str,
    error_message: str | None = None,
) -> None:
    """Persist an upload audit record to MongoDB.

    Args:
        filename: Original uploaded CSV filename.
        row_count: Number of valid rows ingested (0 on failure).
        status: Either 'success' or 'failed'.
        error_message: Optional validation or processing error detail.
    """
    collection = get_upload_logs_collection()
    doc: dict[str, Any] = {
        "filename": filename,
        "row_count": row_count,
        "status": status,
        "error_message": error_message,
        "uploaded_at": datetime.now(timezone.utc),
    }
    collection.insert_one(doc)


def fetch_recent_upload_logs(limit: int = 20) -> list[dict[str, Any]]:
    """Return the most recent upload log entries sorted newest-first."""
    collection = get_upload_logs_collection()
    cursor = collection.find({}, {"_id": 0}).sort("uploaded_at", -1).limit(limit)
    results: list[dict[str, Any]] = []
    for item in cursor:
        if isinstance(item.get("uploaded_at"), datetime):
            item["uploaded_at"] = item["uploaded_at"].isoformat()
        results.append(item)
    return results
