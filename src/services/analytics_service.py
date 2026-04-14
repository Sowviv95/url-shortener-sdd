"""
Analytics service — referrer recording and analytics retrieval.

Traceability:
  - REQ-SHORT-010: Record referrer data on each redirect.
  - REQ-SHORT-011: Retrieve analytics (click count, last accessed, referrers).
  - REQ-SHORT-014: Raise application-specific exceptions for consistent error handling.
"""

from typing import Optional

from sqlalchemy.orm import Session

from src.exceptions import ShortCodeNotFoundError
from src.repositories import referrer_repository, url_repository
from src.schemas.url import AnalyticsResponse, ReferrerOut


def record_referrer(db: Session, url_id: int, referrer: Optional[str]) -> None:
    """Record a referrer for a redirect event.

    REQ-SHORT-010: If a Referer header is present, record it.
    If absent, record as null (direct traffic).

    Args:
        db: Active database session.
        url_id: The ID of the shortened URL record.
        referrer: The Referer header value, or None for direct traffic.
    """
    # REQ-SHORT-010: Upsert referrer — insert or increment count.
    referrer_repository.upsert(db, url_id, referrer)


def get_analytics(db: Session, short_code: str) -> AnalyticsResponse:
    """Retrieve analytics data for a shortened URL.

    REQ-SHORT-011: Response MUST include short_code, original_url,
    created_at, click_count, last_accessed, and referrers.

    Args:
        db: Active database session.
        short_code: The short code to retrieve analytics for.

    Returns:
        AnalyticsResponse with full analytics data.

    Raises:
        ShortCodeNotFoundError: If the short code does not exist (HTTP 404).
    """
    # REQ-SHORT-011: Look up URL with eagerly loaded referrer data.
    url_record = url_repository.get_with_referrers(db, short_code)
    if url_record is None:
        # REQ-SHORT-014: Consistent error response.
        raise ShortCodeNotFoundError()

    # REQ-SHORT-010: Build aggregated referrer breakdown.
    referrers = [
        ReferrerOut(referrer=r.referrer, count=r.count)
        for r in url_record.referrers
    ]

    return AnalyticsResponse(
        short_code=url_record.short_code,
        original_url=url_record.original_url,
        created_at=url_record.created_at,
        expires_at=url_record.expires_at,
        click_count=url_record.click_count,
        # REQ-SHORT-009: last_accessed maps from model's last_accessed_at.
        last_accessed=url_record.last_accessed_at,
        referrers=referrers,
    )
