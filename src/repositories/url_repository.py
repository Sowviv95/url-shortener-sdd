"""
Database access layer for ShortenedURL records.

Traceability:
  - REQ-SHORT-003: Persistent CRUD for URL mappings.
  - REQ-SHORT-005: Lookup by original URL for duplicate/idempotent handling.
  - REQ-SHORT-008: Atomic click count increment.
  - REQ-SHORT-009: Last accessed timestamp update.
  - REQ-SHORT-011: Retrieve URL with joined analytics data.
  - REQ-SHORT-013: Expiry data available for service-layer enforcement.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import update
from sqlalchemy.orm import Session, joinedload

from src.models.url import ShortenedURL


def create(
    db: Session,
    short_code: str,
    original_url: str,
    expires_at: Optional[datetime] = None,
) -> ShortenedURL:
    """Persist a new URL mapping.

    REQ-SHORT-003: All URL mappings MUST be stored in a persistent database.
    """
    url_record = ShortenedURL(
        short_code=short_code,
        original_url=original_url,
        expires_at=expires_at,
    )
    db.add(url_record)
    db.commit()
    db.refresh(url_record)
    return url_record


def get_by_short_code(db: Session, short_code: str) -> Optional[ShortenedURL]:
    """Look up a URL mapping by its short code.

    REQ-SHORT-004: Used by redirect flow.
    REQ-SHORT-013: Returned record includes expires_at; expiry enforcement
    handled at service layer.
    """
    return db.query(ShortenedURL).filter(
        ShortenedURL.short_code == short_code
    ).first()


def get_by_original_url(db: Session, original_url: str) -> Optional[ShortenedURL]:
    """Look up a URL mapping by its original URL.

    REQ-SHORT-005: If the exact same original URL already exists,
    the system MUST return the existing mapping.
    REQ-SHORT-005: original_url must be normalized before lookup
    (caller is responsible for calling normalize_url first).
    """
    return db.query(ShortenedURL).filter(
        ShortenedURL.original_url == original_url
    ).first()


def get_with_referrers(db: Session, short_code: str) -> Optional[ShortenedURL]:
    """Look up a URL mapping with eagerly loaded referrer data.

    REQ-SHORT-011: Analytics retrieval requires URL record plus referrer breakdown.
    """
    return db.query(ShortenedURL).options(
        joinedload(ShortenedURL.referrers)
    ).filter(
        ShortenedURL.short_code == short_code
    ).first()


def delete(db: Session, short_code: str) -> bool:
    """Delete a URL mapping and its associated analytics data.

    REQ-SHORT-003: Cascade delete removes referrer_stats (FK ondelete=CASCADE).

    Returns:
        True if a record was deleted, False if not found.
    """
    url_record = get_by_short_code(db, short_code)
    if url_record is None:
        return False
    db.delete(url_record)
    db.commit()
    return True


def increment_click_count(db: Session, url_id: int) -> None:
    """Atomically increment the click counter by 1.

    REQ-SHORT-008: Each successful redirect MUST increment click_count by exactly 1.
    NFR-SHORT-009: MUST use atomic SQL operation to prevent lost updates.
    """
    db.execute(
        update(ShortenedURL)
        .where(ShortenedURL.id == url_id)
        .values(click_count=ShortenedURL.click_count + 1)
    )
    db.commit()


def update_last_accessed(db: Session, url_id: int, timestamp: datetime) -> None:
    """Update the last accessed timestamp for a URL.

    REQ-SHORT-009: Each successful redirect MUST update last_accessed_at
    to the current UTC timestamp.
    """
    db.execute(
        update(ShortenedURL)
        .where(ShortenedURL.id == url_id)
        .values(last_accessed_at=timestamp)
    )
    db.commit()
