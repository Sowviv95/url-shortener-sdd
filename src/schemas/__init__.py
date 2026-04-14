"""Pydantic schemas for request validation and response serialization."""

from src.schemas.url import ShortenRequest, ShortenResponse, AnalyticsResponse, ReferrerOut  # noqa: F401
from src.schemas.error import ErrorDetail, ErrorResponse  # noqa: F401
