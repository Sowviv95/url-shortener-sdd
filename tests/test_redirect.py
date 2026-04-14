"""
Tests for GET /{short_code} redirect endpoint.

Covers:
  - GHK-SHORT-002: Redirect via short code and track analytics
  - GHK-SHORT-005: Expired short URL returns 410 Gone
  - GHK-SHORT-006: Non-existent short code returns 404
  - REQ-SHORT-004: HTTP 302 redirect with Location header
  - REQ-SHORT-008: Click count incremented on redirect
  - REQ-SHORT-009: Last accessed timestamp updated on redirect
  - REQ-SHORT-010: Referrer recorded on redirect
  - REQ-SHORT-013: Expiry enforcement
"""

from datetime import datetime, timezone, timedelta


# ---------------------------------------------------------------------------
# GHK-SHORT-002: Redirect via short code and track analytics
# ---------------------------------------------------------------------------

class TestRedirectSuccess:
    """GHK-SHORT-002: Redirect to original URL and record analytics."""

    def test_redirect_returns_302(self, client, seed_url):
        """REQ-SHORT-004: Valid short code returns HTTP 302."""
        seed_url("abc123", "https://www.example.com/page")
        resp = client.get("/abc123")
        assert resp.status_code == 302

    def test_redirect_location_header(self, client, seed_url):
        """REQ-SHORT-004: Location header points to original URL."""
        seed_url("abc123", "https://www.example.com/page")
        resp = client.get("/abc123")
        assert resp.headers["location"] == "https://www.example.com/page"

    def test_redirect_increments_click_count(self, client, seed_url, db):
        """REQ-SHORT-008: Each redirect increments click_count by 1."""
        record = seed_url("clicks1", "https://www.example.com/clicks", click_count=5)
        client.get("/clicks1")
        db.refresh(record)
        assert record.click_count == 6

    def test_redirect_updates_last_accessed(self, client, seed_url, db):
        """REQ-SHORT-009: Last accessed timestamp is updated."""
        record = seed_url("access1", "https://www.example.com/access")
        assert record.last_accessed_at is None
        client.get("/access1")
        db.refresh(record)
        assert record.last_accessed_at is not None

    def test_redirect_records_referrer(self, client, seed_url, db):
        """REQ-SHORT-010: Referer header is recorded."""
        from src.models.referrer import ReferrerStat
        record = seed_url("ref001", "https://www.example.com/ref")
        client.get("/ref001", headers={"Referer": "https://twitter.com"})
        refs = db.query(ReferrerStat).filter_by(url_id=record.id).all()
        referrers = {r.referrer for r in refs}
        assert "https://twitter.com" in referrers

    def test_redirect_records_null_referrer_for_direct(self, client, seed_url, db):
        """REQ-SHORT-010: Missing Referer is recorded as null (direct traffic)."""
        from src.models.referrer import ReferrerStat
        record = seed_url("direct1", "https://www.example.com/direct")
        client.get("/direct1")  # No Referer header
        refs = db.query(ReferrerStat).filter_by(url_id=record.id).all()
        assert any(r.referrer is None for r in refs)

    def test_redirect_multiple_increments(self, client, seed_url, db):
        """REQ-SHORT-008: Multiple redirects correctly increment."""
        record = seed_url("multi1", "https://www.example.com/multi", click_count=0)
        client.get("/multi1")
        client.get("/multi1")
        client.get("/multi1")
        db.refresh(record)
        assert record.click_count == 3


# ---------------------------------------------------------------------------
# GHK-SHORT-005: Expired short URL returns 410 Gone
# ---------------------------------------------------------------------------

class TestRedirectExpired:
    """GHK-SHORT-005: Attempt to access an expired short URL."""

    def test_expired_url_returns_410(self, client, seed_url):
        """REQ-SHORT-013: Expired URL returns HTTP 410."""
        past = datetime(2024, 1, 1, tzinfo=timezone.utc)
        seed_url("exp001", "https://www.example.com/expired", expires_at=past)
        resp = client.get("/exp001")
        assert resp.status_code == 410

    def test_expired_url_error_code(self, client, seed_url):
        """REQ-SHORT-013: Error code is URL_EXPIRED."""
        past = datetime(2024, 1, 1, tzinfo=timezone.utc)
        seed_url("exp002", "https://www.example.com/expired2", expires_at=past)
        resp = client.get("/exp002")
        assert resp.json()["error"]["code"] == "URL_EXPIRED"
        assert resp.json()["error"]["message"] == "URL has expired"

    def test_expired_url_does_not_increment_clicks(self, client, seed_url, db):
        """REQ-SHORT-013: Expired URLs MUST NOT increment click count."""
        past = datetime(2024, 1, 1, tzinfo=timezone.utc)
        record = seed_url("exp003", "https://www.example.com/exp3", expires_at=past, click_count=0)
        client.get("/exp003")
        db.refresh(record)
        assert record.click_count == 0

    def test_non_expired_url_redirects(self, client, seed_url):
        """REQ-SHORT-013: Non-expired URL with future expires_at still redirects."""
        future = datetime.now(timezone.utc) + timedelta(days=30)
        seed_url("future1", "https://www.example.com/future", expires_at=future)
        resp = client.get("/future1")
        assert resp.status_code == 302

    def test_no_expiry_url_redirects(self, client, seed_url):
        """REQ-SHORT-012: URL without expires_at never expires."""
        seed_url("noexp1", "https://www.example.com/noexp")
        resp = client.get("/noexp1")
        assert resp.status_code == 302


# ---------------------------------------------------------------------------
# GHK-SHORT-006: Non-existent short code returns 404
# ---------------------------------------------------------------------------

class TestRedirectNotFound:
    """GHK-SHORT-006: Access a short code that does not exist."""

    def test_not_found_returns_404(self, client):
        """REQ-SHORT-004: Non-existent short code returns HTTP 404."""
        resp = client.get("/nonexist")
        assert resp.status_code == 404

    def test_not_found_error_code(self, client):
        """REQ-SHORT-014: Error code is NOT_FOUND."""
        resp = client.get("/nonexist")
        assert resp.json()["error"]["code"] == "NOT_FOUND"
        assert resp.json()["error"]["message"] == "Short URL not found"
