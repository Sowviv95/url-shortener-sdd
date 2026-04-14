"""
Error response schemas.

REQ-SHORT-014: All error responses MUST follow the structure
{"error": {"code": "<CODE>", "message": "<text>"}}.
"""

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """Machine-readable error code and human-readable message."""

    # REQ-SHORT-014: Consistent error codes (INVALID_URL, MISSING_FIELD,
    # NOT_FOUND, URL_EXPIRED, MALICIOUS_URL, RATE_LIMIT_EXCEEDED, INTERNAL_ERROR).
    code: str
    message: str


class ErrorResponse(BaseModel):
    """Top-level error envelope returned by all error responses."""

    error: ErrorDetail
