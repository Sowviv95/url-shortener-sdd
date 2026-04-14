"""
Analytics endpoint.

Traceability:
  - REQ-SHORT-011: GET /api/v1/analytics/{short_code} — retrieve analytics data.
  - REQ-SHORT-014: Returns 404 if short code not found.
  - CR-005: Short code path parameter validated against CODE_PATTERN.
"""

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from src.database import get_db
from src.schemas.url import AnalyticsResponse
from src.services import analytics_service

router = APIRouter(prefix="/api/v1", tags=["analytics"])

# CR-005: Shared pattern for short code validation.
SHORT_CODE_PATTERN = r"^[a-zA-Z0-9]{6,10}$"


@router.get("/analytics/{short_code}", response_model=AnalyticsResponse)
def get_analytics(
    short_code: str = Path(..., pattern=SHORT_CODE_PATTERN),
    db: Session = Depends(get_db),
):
    """Retrieve analytics data for a shortened URL.

    REQ-SHORT-011: Response includes short_code, original_url, created_at,
    click_count, last_accessed, and referrers.
    """
    return analytics_service.get_analytics(db, short_code)
