"""
In-memory sliding window rate limiter middleware.

NFR-SHORT-004: The system SHALL enforce rate limiting of no more than 100
requests per minute per IP address on the shortening endpoint.

CR-002: Applies to POST /api/v1/shorten, GET /{short_code},
and GET /api/v1/analytics/*.
"""

import time
from collections import defaultdict
from threading import Lock

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.config import RATE_LIMIT_PER_MINUTE

# Sliding window: map of IP -> list of request timestamps
_request_log: dict[str, list[float]] = defaultdict(list)
_lock = Lock()

# Paths subject to rate limiting.
_RATE_LIMITED_PREFIXES = ("/api/v1/shorten",)
_RATE_LIMITED_METHODS_ANY_PATH = {"GET"}


def _is_rate_limited_request(method: str, path: str) -> bool:
    """Determine whether a request should be rate-limited."""
    # POST /api/v1/shorten — primary target per NFR-SHORT-004.
    if method == "POST" and path.startswith("/api/v1/shorten"):
        return True
    # GET /api/v1/analytics/* — optional, low cost to include.
    if method == "GET" and path.startswith("/api/v1/analytics"):
        return True
    # GET /{short_code} — redirect endpoint. Exclude /health and /api/*.
    if method == "GET" and not path.startswith("/api/") and path != "/health":
        return True
    return False


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Per-IP sliding window rate limiter.

    NFR-SHORT-004: 100 requests per minute per IP (configurable).
    Returns HTTP 429 with Retry-After header when limit is exceeded.
    """

    async def dispatch(self, request: Request, call_next):
        if not _is_rate_limited_request(request.method, request.url.path):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        window = 60.0  # 1 minute

        with _lock:
            # Prune timestamps outside the window.
            timestamps = _request_log[client_ip]
            cutoff = now - window
            _request_log[client_ip] = [t for t in timestamps if t > cutoff]
            timestamps = _request_log[client_ip]

            if len(timestamps) >= RATE_LIMIT_PER_MINUTE:
                # NFR-SHORT-004: Return HTTP 429 with Retry-After header.
                oldest_in_window = timestamps[0]
                retry_after = int(oldest_in_window + window - now) + 1
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": {
                            "code": "RATE_LIMIT_EXCEEDED",
                            "message": "Too many requests. Please try again later.",
                        }
                    },
                    headers={"Retry-After": str(retry_after)},
                )

            timestamps.append(now)

        return await call_next(request)
