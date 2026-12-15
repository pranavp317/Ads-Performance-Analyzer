"""Unit tests for CSV validation and parsing."""

import pytest

from app.services.upload_service import CsvValidationError, validate_and_parse_csv


VALID_CSV = (
    "campaign_id,campaign_name,channel,date,impressions,clicks,spend,conversions,revenue\n"
    "CMP-1,Brand Search,Google Search,2025-01-01,10000,400,500.00,25,2500.00\n"
    "CMP-2,Meta Retargeting,Meta Ads,2025-01-01,8000,240,300.50,15,1200.00\n"
)


def test_valid_csv_parses_cleanly() -> None:
    """Valid CSV bytes produce a typed DataFrame with expected row count."""
    df = validate_and_parse_csv(VALID_CSV.encode("utf-8"))
    assert len(df) == 2
    assert list(df.columns) == [
        "campaign_id",
        "campaign_name",
        "channel",
        "date",
        "impressions",
        "clicks",
        "spend",
        "conversions",
        "revenue",
    ]
    assert df["impressions"].iloc[0] == 10000
    assert df["spend"].iloc[1] == 300.50


def test_empty_csv_raises_validation_error() -> None:
    """Empty file raises CsvValidationError."""
    with pytest.raises(CsvValidationError, match="empty"):
        validate_and_parse_csv(b"")


def test_missing_required_column_raises_error() -> None:
    """CSV missing 'revenue' column fails with clear message."""
    bad_csv = (
        "campaign_id,campaign_name,channel,date,impressions,clicks,spend,conversions\n"
        "CMP-1,Brand Search,Google Search,2025-01-01,10000,400,500.00,25\n"
    )
    with pytest.raises(CsvValidationError, match="Missing required column"):
        validate_and_parse_csv(bad_csv.encode("utf-8"))


def test_negative_values_raise_error() -> None:
    """Negative spend or impressions are rejected."""
    bad_csv = (
        "campaign_id,campaign_name,channel,date,impressions,clicks,spend,conversions,revenue\n"
        "CMP-1,Brand Search,Google Search,2025-01-01,10000,400,-50.00,25,2500.00\n"
    )
    with pytest.raises(CsvValidationError, match="negative values"):
        validate_and_parse_csv(bad_csv.encode("utf-8"))


def test_invalid_date_raises_error() -> None:
    """Unparseable date string is rejected with row hint."""
    bad_csv = (
        "campaign_id,campaign_name,channel,date,impressions,clicks,spend,conversions,revenue\n"
        "CMP-1,Brand Search,Google Search,not-a-date,10000,400,50.00,25,2500.00\n"
    )
    with pytest.raises(CsvValidationError, match="Invalid date format"):
        validate_and_parse_csv(bad_csv.encode("utf-8"))


def test_missing_cell_raises_error() -> None:
    """Missing numeric cell is rejected."""
    bad_csv = (
        "campaign_id,campaign_name,channel,date,impressions,clicks,spend,conversions,revenue\n"
        "CMP-1,Brand Search,Google Search,2025-01-01,10000,,50.00,25,2500.00\n"
    )
    with pytest.raises(CsvValidationError, match="Missing values detected"):
        validate_and_parse_csv(bad_csv.encode("utf-8"))
