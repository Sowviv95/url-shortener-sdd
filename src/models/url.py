"""
ShortenedURL model — stores URL mappings and per-URL analytics counters.

Traceability:
  - REQ-SHORT-003: Persistent storage of all URL mappings.
  - REQ-SHORT-008: click_count field for click tracking.
  - REQ-SHORT-009: last_accessed_at field for timestamp tracking.
  - REQ-SHORT-012: expires_at field for optional expiration.
  - REQ-SHORT-013: Expiry enforcement handled at service layer using expires_at.
  - NFR-SHORT-008: All timestamps stored in UTC.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class ShortenedURL(Base):
    __tablename__ = "shortened_urls"

    id: Mapped[int] = mapped_column(
        primary_key=True, autoincrement=True
    )

    # REQ-SHORT-002: Unique short code, 6–10 alphanumeric characters.
    short_code: Mapped[str] = mapped_column(
        String(10), unique=True, nullable=False, index=True
    )

    # REQ-SHORT-003: The original URL being shortened.
    # REQ-SHORT-005: Supports duplicate URL lookup for idempotency.
    original_url: Mapped[str] = mapped_column(
        Text, nullable=False, index=True
    )

    # REQ-SHORT-003: Creation timestamp.
    # NFR-SHORT-008: UTC timestamps for consistency.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # REQ-SHORT-012: Optional expiration datetime in UTC.
    # REQ-SHORT-013: Expiry enforcement handled at service layer using expires_at.
    # Null means the URL never expires.
    expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # REQ-SHORT-008: Click counter, starts at 0, incremented atomically.
    click_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )

    # REQ-SHORT-009: Timestamp of most recent redirect, null if never accessed.
    last_accessed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Soft-delete flag: allows deactivation without losing data.
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    # REQ-SHORT-010: One-to-many relationship with referrer statistics.
    referrers: Mapped[list["ReferrerStat"]] = relationship(
        back_populates="shortened_url", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<ShortenedURL {self.short_code} -> {self.original_url[:50]}>"


# Import here to resolve forward reference used in relationship above.
from src.models.referrer import ReferrerStat  # noqa: E402, F401
