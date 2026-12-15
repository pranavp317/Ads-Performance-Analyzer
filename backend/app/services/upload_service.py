"""CSV validation and PostgreSQL ingestion service."""

from io import BytesIO
from typing import Any

import pandas as pd
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models.campaign import Campaign, DailyMetric


REQUIRED_COLUMNS: tuple[str, ...] = (
    "campaign_id",
    "campaign_name",
    "channel",
    "date",
    "impressions",
    "clicks",
    "spend",
    "conversions",
    "revenue",
)

INT_COLUMNS: tuple[str, ...] = ("impressions", "clicks", "conversions")
FLOAT_COLUMNS: tuple[str, ...] = ("spend", "revenue")
STRING_COLUMNS: tuple[str, ...] = ("campaign_id", "campaign_name", "channel")


class CsvValidationError(ValueError):
    """Raised when an uploaded CSV fails schema, type, or value validation."""


def validate_and_parse_csv(file_bytes: bytes) -> pd.DataFrame:
    """Validate raw CSV bytes and return a clean, typed Pandas DataFrame.

    Raises:
        CsvValidationError: If the file is empty, malformed, missing required
            columns, contains nulls, invalid dates, non-numeric values, or
            negative numbers.
    """
    if not file_bytes or not file_bytes.strip():
        raise CsvValidationError("Uploaded CSV file is empty.")

    try:
        df = pd.read_csv(BytesIO(file_bytes))
    except Exception as exc:
        raise CsvValidationError(f"Could not parse CSV file: {exc}") from exc

    if df.empty:
        raise CsvValidationError("CSV contains a header row but no data rows.")

    # Normalize column headers (strip whitespace)
    df.columns = [str(col).strip() for col in df.columns]

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise CsvValidationError(
            f"Missing required column(s): {', '.join(missing_cols)}. "
            f"Expected columns: {', '.join(REQUIRED_COLUMNS)}."
        )

    # Keep only expected columns in deterministic order
    df = df[list(REQUIRED_COLUMNS)].copy()

    # Check for missing/null values across required columns
    null_counts = df.isna().sum()
    cols_with_nulls = [
        f"{col} ({int(count)} missing)"
        for col, count in null_counts.items()
        if count > 0
    ]
    if cols_with_nulls:
        raise CsvValidationError(
            f"Missing values detected in: {', '.join(cols_with_nulls)}."
        )

    # Validate non-empty strings
    for col in STRING_COLUMNS:
        df[col] = df[col].astype(str).str.strip()
        if (df[col] == "").any():
            raise CsvValidationError(
                f"Column '{col}' contains empty string values."
            )

    # Validate dates
    parsed_dates = pd.to_datetime(df["date"], errors="coerce", format="mixed")
    if parsed_dates.isna().any():
        bad_rows = (parsed_dates[parsed_dates.isna()].index + 2).tolist()[:5]
        raise CsvValidationError(
            f"Invalid date format in column 'date' at CSV row(s): {bad_rows}. "
            "Use YYYY-MM-DD."
        )
    df["date"] = parsed_dates.dt.date

    # Validate integer and float columns
    for col in INT_COLUMNS:
        numeric_series = pd.to_numeric(df[col], errors="coerce")
        if numeric_series.isna().any():
            raise CsvValidationError(
                f"Column '{col}' must contain valid integers."
            )
        if (numeric_series < 0).any():
            raise CsvValidationError(
                f"Column '{col}' cannot contain negative values."
            )
        if (numeric_series % 1 != 0).any():
            raise CsvValidationError(
                f"Column '{col}' must contain whole integers (no decimals)."
            )
        df[col] = numeric_series.astype(int)

    for col in FLOAT_COLUMNS:
        numeric_series = pd.to_numeric(df[col], errors="coerce")
        if numeric_series.isna().any():
            raise CsvValidationError(
                f"Column '{col}' must contain valid numbers."
            )
        if (numeric_series < 0).any():
            raise CsvValidationError(
                f"Column '{col}' cannot contain negative values."
            )
        df[col] = numeric_series.astype(float).round(2)

    return df


def ingest_dataframe(db: Session, df: pd.DataFrame) -> dict[str, int]:
    """Upsert campaigns and daily metrics into PostgreSQL.

    Uses PostgreSQL ON CONFLICT DO UPDATE so re-uploading overlapping dates
    updates metrics idempotently instead of creating duplicate rows.
    """
    campaigns_df = (
        df[["campaign_id", "campaign_name", "channel"]]
        .drop_duplicates(subset=["campaign_id"], keep="last")
    )

    campaign_records: list[dict[str, Any]] = [
        {
            "id": row["campaign_id"],
            "name": row["campaign_name"],
            "channel": row["channel"],
        }
        for row in campaigns_df.to_dict(orient="records")
    ]

    if campaign_records:
        stmt = pg_insert(Campaign).values(campaign_records)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={
                "name": stmt.excluded.name,
                "channel": stmt.excluded.channel,
            },
        )
        db.execute(stmt)

    # Deduplicate (campaign_id, date) within the same CSV if needed
    metrics_df = df.drop_duplicates(subset=["campaign_id", "date"], keep="last")
    metric_records: list[dict[str, Any]] = metrics_df[
        [
            "campaign_id",
            "date",
            "impressions",
            "clicks",
            "spend",
            "conversions",
            "revenue",
        ]
    ].to_dict(orient="records")

    # Batch upserts in chunks of 1000 to keep SQL parameter counts safe
    chunk_size = 1000
    for idx in range(0, len(metric_records), chunk_size):
        chunk = metric_records[idx : idx + chunk_size]
        m_stmt = pg_insert(DailyMetric).values(chunk)
        m_stmt = m_stmt.on_conflict_do_update(
            constraint="uq_campaign_date",
            set_={
                "impressions": m_stmt.excluded.impressions,
                "clicks": m_stmt.excluded.clicks,
                "spend": m_stmt.excluded.spend,
                "conversions": m_stmt.excluded.conversions,
                "revenue": m_stmt.excluded.revenue,
            },
        )
        db.execute(m_stmt)

    db.commit()
    return {
        "rows_processed": len(metric_records),
        "campaigns_upserted": len(campaign_records),
    }
