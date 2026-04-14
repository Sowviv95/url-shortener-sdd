"""
Redirect endpoint.

Traceability:
  - REQ-SHORT-004: GET /{short_code} redirects to the original URL via HTTP 302.
  - REQ-SHORT-008: Click count incremented on successful redirect.
  - REQ-SHORT-009: Last accessed timestamp updated on successful redirect.
  - REQ-SHORT-010: Referrer recorded on successful redirect.
  - REQ-SHORT-013: Expired URLs return HTTP 410 (handled by url_service).
  - CR-001: Defense-in-depth re-validation of stored URL before redirect.
  - CR-005: Short code path parameter validated against CODE_PATTERN.
"""

from typing import Optional

from fastapi import APIRouter, Depends, Header, Path
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from src.database import get_db
from src.exceptions import InvalidURLError
from src.services import analytics_service, url_service

router = APIRouter(tags=["redirect"])


# CR-005: Validate short_code format before hitting the database.
SHORT_CODE_PATTERN = r"^[a-zA-Z0-9]{6,10}$"


@router.get("/{short_code}")
def redirect_to_original(
    short_code: str = Path(..., pattern=SHORT_CODE_PATTERN),
    referer: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Redirect to the original URL associated with the given short code.

    REQ-SHORT-004: Return HTTP 302 with Location header set to original URL.
    REQ-SHORT-008: Click count incremented by url_service.resolve_redirect.
    REQ-SHORT-009: Last accessed updated by url_service.resolve_redirect.
    REQ-SHORT-010: Referrer recorded after successful redirect resolution.
    """
    # REQ-SHORT-004, REQ-SHORT-013: Resolve short code (enforces expiry).
    url_record = url_service.resolve_redirect(db, short_code)

    # CR-001: Defense-in-depth — re-validate stored URL scheme before redirect.
    # Prevents open redirect if database is compromised.
    original = url_record.original_url
    if not original.startswith(("http://", "https://")):
        raise InvalidURLError("Stored URL has an invalid scheme")

    # REQ-SHORT-010: Record referrer (null for direct traffic).
    analytics_service.record_referrer(db, url_record.id, referer)

    # REQ-SHORT-004: HTTP 302 temporary redirect for analytics tracking.
    return RedirectResponse(url=original, status_code=302)
