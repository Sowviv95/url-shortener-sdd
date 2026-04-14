"""
Custom exception classes mapped to HTTP error codes.
REQ-SHORT-014: Consistent error response format.
"""


class AppError(Exception):
    """Base exception for application errors."""

    def __init__(self, code: str, message: str, status_code: int):
        self.code = code
        self.message = message
        self.status_code = status_code
        super().__init__(message)


# REQ-SHORT-006
class InvalidURLError(AppError):
    def __init__(self, message: str = "Invalid URL format"):
        super().__init__(code="INVALID_URL", message=message, status_code=400)


class MissingFieldError(AppError):
    def __init__(self, message: str = "The 'url' field is required"):
        super().__init__(code="MISSING_FIELD", message=message, status_code=400)


# REQ-SHORT-004, REQ-SHORT-013
class ShortCodeNotFoundError(AppError):
    def __init__(self, message: str = "Short URL not found"):
        super().__init__(code="NOT_FOUND", message=message, status_code=404)


class URLExpiredError(AppError):
    def __init__(self, message: str = "URL has expired"):
        super().__init__(code="URL_EXPIRED", message=message, status_code=410)


# REQ-SHORT-007
class MaliciousURLError(AppError):
    def __init__(self, message: str = "URL is flagged as malicious"):
        super().__init__(code="MALICIOUS_URL", message=message, status_code=422)


# NFR-SHORT-004
class RateLimitExceededError(AppError):
    def __init__(self, message: str = "Too many requests. Please try again later."):
        super().__init__(code="RATE_LIMIT_EXCEEDED", message=message, status_code=429)
