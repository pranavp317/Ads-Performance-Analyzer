"""ORM models for advertising campaigns and daily performance metrics."""

from datetime import date
from sqlalchemy import (
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Campaign(Base):
    """Represents a marketing campaign across an advertising channel."""

    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    channel: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    daily_metrics: Mapped[list["DailyMetric"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
    )


class DailyMetric(Base):
    """Daily performance snapshot for a single campaign."""

    __tablename__ = "daily_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    campaign_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("campaigns.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    impressions: Mapped[int] = mapped_column(Integer, nullable=False)
    clicks: Mapped[int] = mapped_column(Integer, nullable=False)
    spend: Mapped[float] = mapped_column(Float, nullable=False)
    conversions: Mapped[int] = mapped_column(Integer, nullable=False)
    revenue: Mapped[float] = mapped_column(Float, nullable=False)

    campaign: Mapped[Campaign] = relationship(back_populates="daily_metrics")

    __table_args__ = (
        UniqueConstraint("campaign_id", "date", name="uq_campaign_date"),
        Index("ix_daily_metrics_campaign_date", "campaign_id", "date"),
    )
