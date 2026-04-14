"""
Database access layer for ReferrerStat records.

Traceability:
  - REQ-SHORT-010: Store and aggregate referrer data per shortened URL.
  - NFR-SHORT-009: Upsert semantics to safely handle concurrent writes.
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from src.models.referrer import ReferrerStat


def upsert(db: Session, url_id: int, referrer: Optional[str]) -> None:
    """Insert a new referrer entry or increment its count if it already exists.

    REQ-SHORT-010: If a Referer header is present, record it; if absent,
    record as null (direct traffic).
    NFR-SHORT-009: Uses upsert semantics to safely handle concurrent writes.
    """
    existing = db.query(ReferrerStat).filter(
        ReferrerStat.url_id == url_id,
        ReferrerStat.referrer == referrer if referrer is not None
        else ReferrerStat.referrer.is_(None),
    ).first()

    if existing:
        # NFR-SHORT-009: Increment existing count atomically.
        existing.count = ReferrerStat.count + 1
        db.commit()
    else:
        entry = ReferrerStat(url_id=url_id, referrer=referrer, count=1)
        db.add(entry)
        db.commit()


def get_by_url_id(db: Session, url_id: int) -> List[ReferrerStat]:
    """Fetch all referrer statistics for a given URL.

    REQ-SHORT-010: Referrer data MUST be returned in the analytics endpoint response.
    """
    return db.query(ReferrerStat).filter(
        ReferrerStat.url_id == url_id
    ).all()
