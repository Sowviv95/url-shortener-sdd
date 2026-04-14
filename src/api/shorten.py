"""
URL shortening and deletion endpoints.

Traceability:
  - REQ-SHORT-001: POST /api/v1/shorten — create a shortened URL.
  - REQ-SHORT-003: DELETE /api/v1/shorten/{short_code} — delete a URL mapping.
  - REQ-SHORT-005: Duplicate URL returns 200 with existing mapping.
  - REQ-SHORT-014: Error responses via global exception handlers.
  - CR-005: Short code path parameter validated against CODE_PATTERN.
"""

from fastapi import APIRouter, Depends, Path
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from src.database import get_db
from src.schemas.url import ShortenRequest, ShortenResponse
from src.services import url_service

router = APIRouter(prefix="/api/v1", tags=["shorten"])

# CR-005: Shared pattern for short code validation.
SHORT_CODE_PATTERN = r"^[a-zA-Z0-9]{6,10}$"


@router.post("/shorten", response_model=ShortenResponse, status_code=201)
def create_short_url(request: ShortenRequest, db: Session = Depends(get_db)):
    """Create a shortened URL from a long URL.

    REQ-SHORT-001: Accept a valid long URL and return a shortened URL.
    REQ-SHORT-005: If the URL was already shortened, return 200 with existing mapping.
    """
    url_record, status_code = url_service.shorten_url(
        db, url=request.url, expires_at=request.expires_at
    )

    # REQ-SHORT-001: Build the full short URL for the response.
    response = ShortenResponse(
        short_code=url_record.short_code,
        short_url=url_service.build_short_url(url_record.short_code),
        original_url=url_record.original_url,
        expires_at=url_record.expires_at,
        created_at=url_record.created_at,
    )

    # REQ-SHORT-005: 201 for new creation, 200 for existing duplicate.
    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json"),
    )


@router.delete("/shorten/{short_code}", status_code=204)
def delete_short_url(
    short_code: str = Path(..., pattern=SHORT_CODE_PATTERN),
    db: Session = Depends(get_db),
):
    """Delete a shortened URL and its associated analytics data.

    REQ-SHORT-003: Cascade delete removes URL mapping and referrer stats.
    REQ-SHORT-014: Returns 404 if short code not found.
    """
    url_service.delete_url(db, short_code)
