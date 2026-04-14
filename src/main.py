"""
FastAPI application entry point.
Wires together routers, exception handlers, middleware, and database initialization.

Traceability:
  - REQ-SHORT-003: Persistent database initialization on startup.
  - REQ-SHORT-014: Global exception handler enforcing consistent error envelope.
  - NFR-SHORT-004: Rate limiting middleware.
  - NFR-SHORT-007: Health check endpoint registration.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.api import health, shorten, redirect, analytics
from src.database import init_db
from src.exceptions import AppError
from src.middleware.rate_limiter import RateLimiterMiddleware


app = FastAPI(
    title="URL Shortener Service",
    version="1.0.0",
    description="A RESTful URL shortening service with analytics and expiration support.",
)

# NFR-SHORT-004: Rate limiting middleware (must be added before routers).
app.add_middleware(RateLimiterMiddleware)

# --- Routers ---
# CR-009: Redirect router MUST be included last — its GET /{short_code}
# catch-all would shadow any top-level routes registered after it.
app.include_router(health.router)       # NFR-SHORT-007: Health check
app.include_router(shorten.router)      # REQ-SHORT-001: URL shortening
app.include_router(analytics.router)    # REQ-SHORT-011: Analytics retrieval
app.include_router(redirect.router)     # REQ-SHORT-004: Redirect (MUST be last)


# REQ-SHORT-014: All error responses MUST follow the structure
# {"error": {"code": "<CODE>", "message": "<text>"}}.
# All responses MUST include Content-Type: application/json.
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


# REQ-SHORT-014, REQ-SHORT-006: Pydantic validation errors (e.g. invalid URL
# format) are converted to the same error envelope used by AppError.
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = first.get("loc", ["", "body"])[-1]
    message = first.get("msg", "Validation error")

    # REQ-SHORT-006: surface URL-specific validation messages.
    if field == "url" and "Value error" in message:
        message = message.replace("Value error, ", "")
        code = "INVALID_URL"
    elif first.get("type") == "missing":
        message = f"The '{field}' field is required"
        code = "MISSING_FIELD"
    else:
        code = "INVALID_URL"

    return JSONResponse(
        status_code=400,
        content={"error": {"code": code, "message": message}},
    )


# CR-010: Catch-all for unhandled exceptions (DB errors, etc.)
# so they return the REQ-SHORT-014 error envelope instead of raw 500.
@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred"}},
    )


@app.on_event("startup")
def on_startup():
    # REQ-SHORT-003: All URL mappings MUST be stored in a persistent database.
    # Creates tables if they do not already exist.
    init_db()
