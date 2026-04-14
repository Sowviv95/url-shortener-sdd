"""
Tests for URL validation and blocklist services.

Covers:
  - REQ-SHORT-005: URL normalization for duplicate handling
  - REQ-SHORT-006: URL format validation
  - REQ-SHORT-007: Malicious URL blocklist
  - REQ-SHORT-012: Expiration datetime validation
"""

from datetime import datetime, timezone, timedelta

from src.exceptions import InvalidURLError, MaliciousURLError
from src.services.validation_service import (
    check_blocklist,
    normalize_url,
    validate_expires_at,
    validate_url,
)

import pytest


# ---------------------------------------------------------------------------
# REQ-SHORT-006: URL format validation
# ---------------------------------------------------------------------------

class TestValidateURL:
    """REQ-SHORT-006: Validate URL format."""

    def test_valid_https_url(self):
        assert validate_url("https://example.com/path") == "https://example.com/path"

    def test_valid_http_url(self):
        assert validate_url("http://example.com") == "http://example.com"

    def test_valid_url_with_query(self):
        assert validate_url("https://example.com/p?q=1&r=2")

    def test_rejects_ftp_scheme(self):
        with pytest.raises(InvalidURLError):
            validate_url("ftp://example.com/file")

    def test_rejects_mailto_scheme(self):
        with pytest.raises(InvalidURLError):
            validate_url("mailto:user@example.com")

    def test_rejects_no_scheme(self):
        with pytest.raises(InvalidURLError):
            validate_url("not-a-url")

    def test_rejects_empty_netloc(self):
        with pytest.raises(InvalidURLError):
            validate_url("http://")

    def test_rejects_empty_string(self):
        with pytest.raises(InvalidURLError):
            validate_url("")


# ---------------------------------------------------------------------------
# REQ-SHORT-005: URL normalization
# ---------------------------------------------------------------------------

class TestNormalizeURL:
    """REQ-SHORT-005: Normalize URL for duplicate comparison."""

    def test_lowercases_scheme(self):
        assert normalize_url("HTTPS://example.com") == "https://example.com"

    def test_lowercases_host(self):
        assert normalize_url("https://EXAMPLE.COM/path") == "https://example.com/path"

    def test_strips_trailing_slash(self):
        assert normalize_url("https://example.com/path/") == "https://example.com/path"

    def test_preserves_path_case(self):
        """RFC 3986 §3.3: Path is case-sensitive."""
        assert normalize_url("https://example.com/Path") == "https://example.com/Path"

    def test_preserves_query(self):
        result = normalize_url("https://example.com/p?q=1")
        assert result == "https://example.com/p?q=1"

    def test_preserves_fragment(self):
        result = normalize_url("https://example.com/p#frag")
        assert result == "https://example.com/p#frag"


# ---------------------------------------------------------------------------
# REQ-SHORT-007: Blocklist checking
# ---------------------------------------------------------------------------

class TestCheckBlocklist:
    """REQ-SHORT-007: Malicious URL detection."""

    def test_rejects_exact_match(self):
        with pytest.raises(MaliciousURLError):
            check_blocklist("https://malicious.example.com/page")

    def test_rejects_subdomain(self):
        with pytest.raises(MaliciousURLError):
            check_blocklist("https://sub.malicious.example.com/page")

    def test_allows_safe_url(self):
        check_blocklist("https://safe.example.com/page")  # should not raise

    def test_allows_when_blocklist_missing(self, tmp_path):
        """REQ-SHORT-007: Missing blocklist file is treated as empty."""
        check_blocklist("https://anything.com", blocklist_path=str(tmp_path / "nonexistent.txt"))


# ---------------------------------------------------------------------------
# REQ-SHORT-012: Expiration validation
# ---------------------------------------------------------------------------

class TestValidateExpiresAt:
    """REQ-SHORT-012: Validate expires_at is in the future."""

    def test_none_is_valid(self):
        validate_expires_at(None)  # should not raise

    def test_future_is_valid(self):
        future = datetime.now(timezone.utc) + timedelta(days=30)
        validate_expires_at(future)  # should not raise

    def test_past_is_rejected(self):
        past = datetime.now(timezone.utc) - timedelta(days=1)
        with pytest.raises(InvalidURLError):
            validate_expires_at(past)

    def test_naive_past_is_rejected(self):
        """NFR-SHORT-008: Naive datetime assumed UTC."""
        naive_past = datetime(2020, 1, 1)
        with pytest.raises(InvalidURLError):
            validate_expires_at(naive_past)
