"""
URL validation and blocklist checking service.

Traceability:
  - REQ-SHORT-006: Validate URL format (RFC 3986, http/https only, max 2048 chars).
  - REQ-SHORT-007: Check URLs against a configurable malicious domain blocklist.
  - REQ-SHORT-012: Validate that expires_at, when provided, is a future datetime.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Set
from urllib.parse import urlparse

from src.config import BLOCKLIST_PATH
from src.exceptions import InvalidURLError, MaliciousURLError

# CR-004: Maximum URL length to prevent storage DoS.
MAX_URL_LENGTH = 2048


# ---------------------------------------------------------------------------
# URL format validation
# ---------------------------------------------------------------------------

def validate_url(url: str) -> str:
    """Validate that a URL conforms to RFC 3986 with http or https scheme.

    REQ-SHORT-006: URLs that do not conform MUST be rejected with HTTP 400.
    URLs with schemes other than http or https MUST be rejected.

    Args:
        url: The raw URL string to validate.

    Returns:
        The validated URL string (unchanged).

    Raises:
        InvalidURLError: If the URL is malformed or uses an unsupported scheme.
    """
    # CR-004: Reject URLs exceeding maximum length.
    if len(url) > MAX_URL_LENGTH:
        raise InvalidURLError(f"URL must not exceed {MAX_URL_LENGTH} characters")

    try:
        parsed = urlparse(url)
    except Exception:
        raise InvalidURLError("Invalid URL format")

    # REQ-SHORT-006: Only http and https schemes are supported.
    if parsed.scheme not in ("http", "https"):
        raise InvalidURLError("Only http and https schemes are supported")

    # REQ-SHORT-006: Must have a valid host.
    if not parsed.netloc:
        raise InvalidURLError("Invalid URL format")

    return url


# ---------------------------------------------------------------------------
# URL normalization
# ---------------------------------------------------------------------------

def normalize_url(url: str) -> str:
    """Normalize a URL for consistent duplicate comparison.

    REQ-SHORT-005: URL comparison MUST be exact string match after
    normalization (trimming trailing slashes, lowercasing scheme and host).

    Args:
        url: A validated URL string.

    Returns:
        The normalized URL string.
    """
    parsed = urlparse(url)
    # Lowercase scheme and host; preserve path case (RFC 3986 §3.3).
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    fragment = f"#{parsed.fragment}" if parsed.fragment else ""
    return f"{scheme}://{netloc}{path}{query}{fragment}"


# ---------------------------------------------------------------------------
# Malicious URL blocklist (CR-003: cached in memory)
# ---------------------------------------------------------------------------

_blocklist_cache: Optional[Set[str]] = None
_blocklist_cache_path: Optional[str] = None


def _load_blocklist(path: str) -> Set[str]:
    """Load blocked domains from a file, with in-memory caching.

    REQ-SHORT-007: The blocklist MUST be configurable (file-based)
    without code changes.
    CR-003: Cached in memory after first load to avoid disk I/O per request.
    """
    global _blocklist_cache, _blocklist_cache_path

    # Return cache if already loaded for this path.
    if _blocklist_cache is not None and _blocklist_cache_path == path:
        return _blocklist_cache

    blocklist_file = Path(path)
    if not blocklist_file.exists():
        _blocklist_cache = set()
        _blocklist_cache_path = path
        return _blocklist_cache

    entries = set()
    for line in blocklist_file.read_text().splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            entries.add(line)

    _blocklist_cache = entries
    _blocklist_cache_path = path
    return _blocklist_cache


def reload_blocklist() -> None:
    """Force-reload the blocklist from disk on next check.

    Useful for testing or after updating the blocklist file at runtime.
    """
    global _blocklist_cache, _blocklist_cache_path
    _blocklist_cache = None
    _blocklist_cache_path = None


def check_blocklist(url: str, blocklist_path: str = BLOCKLIST_PATH) -> None:
    """Check a URL against the malicious domain blocklist.

    REQ-SHORT-007: URLs matching entries in the blocklist MUST be rejected
    with HTTP 422. The check MUST occur before any persistence or code generation.

    Args:
        url: A validated URL string.
        blocklist_path: Path to the blocklist file.

    Raises:
        MaliciousURLError: If the URL's domain matches a blocklist entry.
    """
    blocklist = _load_blocklist(blocklist_path)
    if not blocklist:
        return

    domain = urlparse(url).netloc.lower()

    # REQ-SHORT-007: Match against exact domain and parent domains.
    # e.g. "sub.evil.com" matches blocklist entry "evil.com".
    parts = domain.split(".")
    for i in range(len(parts)):
        candidate = ".".join(parts[i:])
        if candidate in blocklist:
            raise MaliciousURLError()


# ---------------------------------------------------------------------------
# Expiration validation
# ---------------------------------------------------------------------------

def validate_expires_at(expires_at: Optional[datetime]) -> None:
    """Validate that an expiration datetime, if provided, is in the future.

    REQ-SHORT-012: If expires_at is provided, it MUST be a future datetime;
    past values MUST be rejected with HTTP 400.

    Args:
        expires_at: Optional expiration datetime to validate.

    Raises:
        InvalidURLError: If expires_at is in the past.
    """
    if expires_at is None:
        return

    now = datetime.now(timezone.utc)

    # Handle naive datetimes by assuming UTC (NFR-SHORT-008).
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        raise InvalidURLError("expires_at must be a future datetime")
