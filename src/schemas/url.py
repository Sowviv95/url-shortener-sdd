"""
Pydantic schemas for URL shortening request/response models.

Traceability:
  - REQ-SHORT-001: ShortenResponse fields (short_code, short_url, original_url, created_at).
  - REQ-SHORT-006: URL format validation in ShortenRequest.
  - REQ-SHORT-011: AnalyticsResponse fields (click_count, last_accessed, referrers).
  - REQ-SHORT-012: Optional expires_at in ShortenRequest.
  - NFR-SHORT-008: All datetime fields serialized as UTC ISO 8601.
  - CR-004: URL length limited to 2048 characters.
"""

from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

from src.services.validation_service import MAX_URL_LENGTH


# ---------------------------------------------------------------------------
# Request
# ---------------------------------------------------------------------------

class ShortenRequest(BaseModel):
    """Request body for POST /api/v1/shorten."""

    # REQ-SHORT-006: MUST be a valid http or https URL per RFC 3986.
    # CR-004: Max length enforced at schema level.
    url: str = Field(..., max_length=MAX_URL_LENGTH)

    # REQ-SHORT-012: Optional UTC expiration datetime.
    expires_at: Optional[datetime] = None

    # REQ-SHORT-006: Validate URL format — reject non-http(s) and malformed URLs.
    @field_validator("url")
    @classmethod
    def validate_url_format(cls, v: str) -> str:
        parsed = urlparse(v)
        if parsed.scheme not in ("http", "https"):
            raise ValueError("Only http and https schemes are supported")
        if not parsed.netloc:
            raise ValueError("Invalid URL format")
        return v


# ---------------------------------------------------------------------------
# Response — shorten (create / duplicate)
# ---------------------------------------------------------------------------

class ShortenResponse(BaseModel):
    """Response body for POST /api/v1/shorten (201 Created / 200 OK).

    REQ-SHORT-001: Response MUST include short_code, short_url, original_url, created_at.
    CR-006: is_active removed — not defined in API contract spec.
    """

    short_code: str
    short_url: str
    original_url: str
    # REQ-SHORT-012: Expiration datetime or null if no expiry.
    expires_at: Optional[datetime] = None
    # NFR-SHORT-008: UTC timestamp.
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Response — analytics
# ---------------------------------------------------------------------------

class ReferrerOut(BaseModel):
    """Single referrer entry in the analytics breakdown.

    REQ-SHORT-010: Referrer URL (or null for direct traffic) with count.
    """

    referrer: Optional[str] = None
    count: int

    model_config = {"from_attributes": True}


class AnalyticsResponse(BaseModel):
    """Response body for GET /api/v1/analytics/{short_code}.

    REQ-SHORT-011: MUST include short_code, original_url, created_at,
    click_count, last_accessed, and referrers.
    CR-006: is_active removed — not defined in API contract spec.
    """

    short_code: str
    original_url: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    # REQ-SHORT-008: Total redirect count.
    click_count: int
    # REQ-SHORT-009: Most recent redirect timestamp, null if never accessed.
    last_accessed: Optional[datetime] = None
    # REQ-SHORT-010: Aggregated referrer breakdown.
    referrers: list[ReferrerOut] = []

    model_config = {"from_attributes": True}
