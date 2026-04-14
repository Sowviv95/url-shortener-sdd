"""
Core business logic for URL shortening, redirect resolution, and deletion.

Traceability:
  - REQ-SHORT-001: Accept a valid URL and return a shortened URL.
  - REQ-SHORT-002: Generate a unique short code (via code_generator).
  - REQ-SHORT-003: Persist URL mapping (via url_repository).
  - REQ-SHORT-004: Resolve short code to original URL for redirect.
  - REQ-SHORT-005: Return existing mapping for duplicate URLs (idempotency).
  - REQ-SHORT-006: Validate URL format (via validation_service).
  - REQ-SHORT-007: Reject malicious URLs (via validation_service).
  - REQ-SHORT-008: Increment click count on redirect (via url_repository).
  - REQ-SHORT-009: Update last accessed timestamp on redirect (via url_repository).
  - REQ-SHORT-012: Validate expires_at is in the future (via validation_service).
  - REQ-SHORT-013: Enforce URL expiration before redirect.
"""

from datetime import datetime, timezone
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from src.config import BASE_URL
from src.exceptions import AppError, ShortCodeNotFoundError, URLExpiredError
from src.models.url import ShortenedURL
from src.repositories import url_repository
from src.services.validation_service import (
    check_blocklist,
    normalize_url,
    validate_expires_at,
    validate_url,
)
from src.utils.code_generator import generate_unique_code


def shorten_url(
    db: Session,
    url: str,
    expires_at: Optional[datetime] = None,
) -> Tuple[ShortenedURL, int]:
    """Shorten a URL: validate, deduplicate, generate code, and persist.

    REQ-SHORT-001: Accept a valid long URL and return a shortened URL.

    Flow:
      1. REQ-SHORT-006: Validate URL format.
      2. REQ-SHORT-007: Check blocklist (before any persistence).
      3. REQ-SHORT-005: Normalize and check for existing mapping.
      4. REQ-SHORT-012: Validate expires_at is in the future.
      5. REQ-SHORT-002: Generate unique short code.
      6. REQ-SHORT-003: Persist new mapping.

    Args:
        db: Active database session.
        url: The raw URL to shorten.
        expires_at: Optional expiration datetime.

    Returns:
        Tuple of (ShortenedURL record, HTTP status code).
        Status is 200 for existing duplicate, 201 for new creation.

    Raises:
        InvalidURLError: If URL format is invalid or expires_at is in the past.
        MaliciousURLError: If URL is on the blocklist.
        AppError: If unique code generation fails after retries (HTTP 500).
    """
    # Step 1 — REQ-SHORT-006: Validate URL format.
    validate_url(url)

    # Step 2 — REQ-SHORT-007: Check blocklist before persistence or code generation.
    check_blocklist(url)

    # Step 3 — REQ-SHORT-005: Normalize URL and check for duplicate.
    normalized = normalize_url(url)
    existing = url_repository.get_by_original_url(db, normalized)
    if existing:
        # REQ-SHORT-005: Return existing mapping with HTTP 200 (not 201).
        return existing, 200

    # Step 4 — REQ-SHORT-012: Validate expiration is in the future.
    validate_expires_at(expires_at)

    # Step 5 — REQ-SHORT-002: Generate collision-resistant unique short code.
    try:
        short_code = generate_unique_code(db)
    except RuntimeError as e:
        # REQ-SHORT-014: Translate to application error (HTTP 500).
        raise AppError(
            code="INTERNAL_ERROR",
            message=str(e),
            status_code=500,
        )

    # Step 6 — REQ-SHORT-003: Persist new URL mapping.
    url_record = url_repository.create(
        db,
        short_code=short_code,
        original_url=normalized,
        expires_at=expires_at,
    )

    return url_record, 201


def resolve_redirect(db: Session, short_code: str) -> ShortenedURL:
    """Resolve a short code to its original URL for redirect.

    REQ-SHORT-004: Look up by short code and return the original URL.
    REQ-SHORT-013: Enforce expiry before redirecting.
    REQ-SHORT-008: Increment click count on successful redirect.
    REQ-SHORT-009: Update last accessed timestamp on successful redirect.

    Args:
        db: Active database session.
        short_code: The short code from the URL path.

    Returns:
        The ShortenedURL record (caller uses original_url for redirect).

    Raises:
        ShortCodeNotFoundError: If the short code does not exist (HTTP 404).
        URLExpiredError: If the URL has expired (HTTP 410).
    """
    # REQ-SHORT-004: Look up by short code.
    url_record = url_repository.get_by_short_code(db, short_code)
    if url_record is None:
        raise ShortCodeNotFoundError()

    # REQ-SHORT-013: Enforce expiry — expired URLs MUST NOT redirect.
    if url_record.expires_at is not None:
        expires = url_record.expires_at
        # NFR-SHORT-008: Handle naive datetimes as UTC.
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            # REQ-SHORT-013: Expired URLs MUST NOT increment click count.
            raise URLExpiredError()

    # REQ-SHORT-008: Increment click count atomically.
    url_repository.increment_click_count(db, url_record.id)

    # REQ-SHORT-009: Update last accessed timestamp to current UTC time.
    now = datetime.now(timezone.utc)
    url_repository.update_last_accessed(db, url_record.id, now)

    return url_record


def delete_url(db: Session, short_code: str) -> None:
    """Delete a shortened URL and its associated analytics data.

    REQ-SHORT-003: Cascade delete removes referrer_stats.

    Args:
        db: Active database session.
        short_code: The short code to delete.

    Raises:
        ShortCodeNotFoundError: If the short code does not exist (HTTP 404).
    """
    deleted = url_repository.delete(db, short_code)
    if not deleted:
        raise ShortCodeNotFoundError()


def build_short_url(short_code: str) -> str:
    """Construct the full short URL from a short code.

    REQ-SHORT-001: Response MUST include the full short_url.
    """
    base = BASE_URL.rstrip("/")
    return f"{base}/{short_code}"
