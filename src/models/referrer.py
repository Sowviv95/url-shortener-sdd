"""
ReferrerStat model — stores aggregated referrer data per shortened URL.

Traceability:
  - REQ-SHORT-010: Capture Referer header and store as (referrer, count) pairs.
  - NFR-SHORT-009: Unique constraint on (url_id, referrer) enables safe upserts.
"""

from typing import Optional

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class ReferrerStat(Base):
    __tablename__ = "referrer_stats"

    id: Mapped[int] = mapped_column(
        primary_key=True, autoincrement=True
    )

    # Foreign key to the shortened URL this referrer data belongs to.
    url_id: Mapped[int] = mapped_column(
        ForeignKey("shortened_urls.id", ondelete="CASCADE"), nullable=False
    )

    # REQ-SHORT-010: The referrer URL, or null for direct traffic.
    referrer: Mapped[Optional[str]] = mapped_column(
        String(2048), nullable=True
    )

    # REQ-SHORT-010: Aggregated click count from this referrer.
    count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1
    )

    shortened_url: Mapped["ShortenedURL"] = relationship(
        back_populates="referrers"
    )

    # NFR-SHORT-009: Unique constraint for atomic upsert support.
    __table_args__ = (
        UniqueConstraint("url_id", "referrer", name="uq_url_referrer"),
    )

    def __repr__(self) -> str:
        return f"<ReferrerStat url_id={self.url_id} referrer={self.referrer} count={self.count}>"


from src.models.url import ShortenedURL  # noqa: E402, F401
