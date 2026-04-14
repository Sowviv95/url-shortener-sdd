"""
Health check endpoint.
NFR-SHORT-007: GET /health MUST return HTTP 200 when the service is operational.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "healthy"}
