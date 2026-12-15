"""CSV upload endpoint and MongoDB audit log retrieval."""

import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pymongo.errors import PyMongoError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.mongo import fetch_recent_upload_logs, log_upload_event
from app.schemas.campaign import UploadLogOut, UploadResponse
from app.services.upload_service import (
    CsvValidationError,
    ingest_dataframe,
    validate_and_parse_csv,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Upload"])


def _safe_mongo_log(
    filename: str,
    row_count: int,
    status_label: str,
    error_message: str | None = None,
) -> None:
    """Write upload log to MongoDB without masking primary validation errors."""
    try:
        log_upload_event(
            filename=filename,
            row_count=row_count,
            status=status_label,
            error_message=error_message,
        )
    except PyMongoError as exc:
        logger.warning("Failed to write upload log to MongoDB: %s", exc)


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and ingest a campaign performance CSV",
)
async def upload_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """Validate an uploaded CSV file, store metrics in PostgreSQL, and log to MongoDB."""
    filename = file.filename or "unknown.csv"
    if not filename.lower().endswith(".csv"):
        msg = "Only .csv files are supported."
        _safe_mongo_log(filename, 0, "failed", msg)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=msg)

    raw_bytes = await file.read()

    try:
        df = validate_and_parse_csv(raw_bytes)
    except CsvValidationError as exc:
        _safe_mongo_log(filename, 0, "failed", str(exc))
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    try:
        stats = ingest_dataframe(db, df)
    except Exception as exc:
        db.rollback()
        msg = f"Database ingestion error: {exc}"
        _safe_mongo_log(filename, 0, "failed", msg)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store campaign data in PostgreSQL.",
        ) from exc

    _safe_mongo_log(filename, stats["rows_processed"], "success")
    return UploadResponse(
        filename=filename,
        rows_processed=stats["rows_processed"],
        campaigns_upserted=stats["campaigns_upserted"],
        status="success",
    )


@router.get(
    "/upload/logs",
    response_model=list[UploadLogOut],
    summary="List recent CSV upload audit logs from MongoDB",
)
def list_upload_logs(limit: int = 20) -> list[UploadLogOut]:
    """Return recent upload history stored in MongoDB."""
    try:
        logs = fetch_recent_upload_logs(limit=limit)
        return [UploadLogOut(**entry) for entry in logs]
    except PyMongoError as exc:
        logger.warning("Could not fetch upload logs from MongoDB: %s", exc)
        return []
