"""
Tests for POST /api/v1/shorten and DELETE /api/v1/shorten/{short_code}.

Covers:
  - GHK-SHORT-001: Successfully shorten a new valid URL
  - GHK-SHORT-004: Return existing short code for duplicate URL (idempotency)
  - GHK-SHORT-007: Reject a malicious URL
  - REQ-SHORT-001: Shorten endpoint returns required fields
  - REQ-SHORT-002: Short code format validation
  - REQ-SHORT-003: Persistence and deletion
  - REQ-SHORT-005: Duplicate handling
  - REQ-SHORT-006: URL format validation
  - REQ-SHORT-012: Expiration validation
  - REQ-SHORT-014: Error response format
"""

import re
from datetime import datetime, timezone, timedelta


# ---------------------------------------------------------------------------
# GHK-SHORT-001: Successfully shorten a new valid URL
# ---------------------------------------------------------------------------

class TestShortenNewURL:
    """GHK-SHORT-001: Successfully shorten a valid URL."""

    def test_shorten_returns_201(self, client):
        """REQ-SHORT-001: POST with valid URL returns HTTP 201."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/very/long/path?query=value"
        })
        assert resp.status_code == 201

    def test_shorten_response_contains_required_fields(self, client):
        """REQ-SHORT-001: Response includes short_code, short_url, original_url, created_at."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/path"
        })
        body = resp.json()
        assert "short_code" in body
        assert "short_url" in body
        assert "original_url" in body
        assert "created_at" in body

    def test_shorten_short_code_format(self, client):
        """REQ-SHORT-002: Short code matches ^[a-zA-Z0-9]{6,10}$."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/format-test"
        })
        code = resp.json()["short_code"]
        assert re.match(r"^[a-zA-Z0-9]{6,10}$", code)

    def test_shorten_content_type_json(self, client):
        """REQ-SHORT-014: Response Content-Type is application/json."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/ct-test"
        })
        assert "application/json" in resp.headers["content-type"]

    def test_shorten_original_url_is_normalized(self, client):
        """REQ-SHORT-005: Stored original_url is normalized (scheme/host lowercased)."""
        resp = client.post("/api/v1/shorten", json={
            "url": "HTTPS://Example.COM/Path"
        })
        body = resp.json()
        assert body["original_url"] == "https://example.com/Path"

    def test_shorten_short_url_contains_short_code(self, client):
        """REQ-SHORT-001: short_url includes the short_code."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/url-check"
        })
        body = resp.json()
        assert body["short_code"] in body["short_url"]

    def test_shorten_with_expiry(self, client):
        """REQ-SHORT-012: Optional expires_at is accepted and returned."""
        future = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/expiring",
            "expires_at": future,
        })
        assert resp.status_code == 201
        assert resp.json()["expires_at"] is not None

    def test_shorten_without_expiry_returns_null(self, client):
        """REQ-SHORT-012: If expires_at omitted, URL does not expire."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://www.example.com/no-expiry"
        })
        assert resp.json()["expires_at"] is None


# ---------------------------------------------------------------------------
# GHK-SHORT-004: Duplicate URL handling (idempotency)
# ---------------------------------------------------------------------------

class TestShortenDuplicate:
    """GHK-SHORT-004: Return existing mapping for duplicate URL."""

    def test_duplicate_returns_200(self, client):
        """REQ-SHORT-005: Duplicate URL returns HTTP 200 (not 201)."""
        client.post("/api/v1/shorten", json={"url": "https://www.example.com/dup"})
        resp2 = client.post("/api/v1/shorten", json={"url": "https://www.example.com/dup"})
        assert resp2.status_code == 200

    def test_duplicate_returns_same_short_code(self, client):
        """REQ-SHORT-005: Same URL returns the same short code."""
        resp1 = client.post("/api/v1/shorten", json={"url": "https://www.example.com/same"})
        resp2 = client.post("/api/v1/shorten", json={"url": "https://www.example.com/same"})
        assert resp1.json()["short_code"] == resp2.json()["short_code"]

    def test_duplicate_normalized_url_matches(self, client):
        """REQ-SHORT-005: Normalized URLs are treated as duplicates."""
        resp1 = client.post("/api/v1/shorten", json={"url": "https://example.com/page/"})
        resp2 = client.post("/api/v1/shorten", json={"url": "HTTPS://Example.COM/page"})
        assert resp2.status_code == 200
        assert resp1.json()["short_code"] == resp2.json()["short_code"]

    def test_duplicate_does_not_create_new_record(self, client, db):
        """REQ-SHORT-005: No new record created for duplicate URL."""
        from src.models.url import ShortenedURL
        client.post("/api/v1/shorten", json={"url": "https://www.example.com/no-dup"})
        count_before = db.query(ShortenedURL).count()
        client.post("/api/v1/shorten", json={"url": "https://www.example.com/no-dup"})
        count_after = db.query(ShortenedURL).count()
        assert count_after == count_before


# ---------------------------------------------------------------------------
# GHK-SHORT-003: Reject invalid URL format
# ---------------------------------------------------------------------------

class TestShortenInvalidURL:
    """GHK-SHORT-003: Reject a malformed URL."""

    def test_invalid_url_returns_400(self, client):
        """REQ-SHORT-006: Malformed URL returns HTTP 400."""
        resp = client.post("/api/v1/shorten", json={"url": "not-a-valid-url"})
        assert resp.status_code == 400

    def test_invalid_url_error_code(self, client):
        """REQ-SHORT-006: Error code is INVALID_URL."""
        resp = client.post("/api/v1/shorten", json={"url": "not-a-valid-url"})
        assert resp.json()["error"]["code"] == "INVALID_URL"

    def test_ftp_scheme_rejected(self, client):
        """REQ-SHORT-006: Non-http/https scheme rejected."""
        resp = client.post("/api/v1/shorten", json={"url": "ftp://example.com/file"})
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "INVALID_URL"

    def test_missing_url_field(self, client):
        """REQ-SHORT-006: Missing url field returns MISSING_FIELD."""
        resp = client.post("/api/v1/shorten", json={})
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "MISSING_FIELD"

    def test_empty_url_rejected(self, client):
        """REQ-SHORT-006: Empty string URL rejected."""
        resp = client.post("/api/v1/shorten", json={"url": ""})
        assert resp.status_code == 400

    def test_past_expiry_rejected(self, client):
        """REQ-SHORT-012: Past expires_at returns HTTP 400."""
        past = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
        resp = client.post("/api/v1/shorten", json={
            "url": "https://example.com/past",
            "expires_at": past,
        })
        assert resp.status_code == 400
        assert "expires_at" in resp.json()["error"]["message"]


# ---------------------------------------------------------------------------
# GHK-SHORT-007: Reject a malicious URL
# ---------------------------------------------------------------------------

class TestShortenMaliciousURL:
    """GHK-SHORT-007: Reject a URL on the blocklist."""

    def test_malicious_url_returns_422(self, client):
        """REQ-SHORT-007: Blocklisted URL returns HTTP 422."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://malicious.example.com/phishing"
        })
        assert resp.status_code == 422

    def test_malicious_url_error_code(self, client):
        """REQ-SHORT-007: Error code is MALICIOUS_URL."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://malicious.example.com/phishing"
        })
        assert resp.json()["error"]["code"] == "MALICIOUS_URL"
        assert resp.json()["error"]["message"] == "URL is flagged as malicious"

    def test_malicious_url_no_record_created(self, client, db):
        """REQ-SHORT-007: No record persisted for malicious URL."""
        from src.models.url import ShortenedURL
        client.post("/api/v1/shorten", json={
            "url": "https://malicious.example.com/no-persist"
        })
        count = db.query(ShortenedURL).count()
        assert count == 0

    def test_malicious_subdomain_rejected(self, client):
        """REQ-SHORT-007: Subdomain of blocked domain is also rejected."""
        resp = client.post("/api/v1/shorten", json={
            "url": "https://sub.malicious.example.com/page"
        })
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# DELETE /api/v1/shorten/{short_code}
# ---------------------------------------------------------------------------

class TestDeleteURL:
    """REQ-SHORT-003: Delete a shortened URL."""

    def test_delete_returns_204(self, client):
        """REQ-SHORT-003: Successful delete returns HTTP 204."""
        resp = client.post("/api/v1/shorten", json={"url": "https://example.com/delete-me"})
        code = resp.json()["short_code"]
        del_resp = client.delete(f"/api/v1/shorten/{code}")
        assert del_resp.status_code == 204

    def test_delete_not_found_returns_404(self, client):
        """REQ-SHORT-014: Deleting non-existent code returns 404."""
        resp = client.delete("/api/v1/shorten/nonexist")
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"

    def test_delete_removes_record(self, client, db):
        """REQ-SHORT-003: Record is removed from database after delete."""
        from src.models.url import ShortenedURL
        resp = client.post("/api/v1/shorten", json={"url": "https://example.com/gone"})
        code = resp.json()["short_code"]
        client.delete(f"/api/v1/shorten/{code}")
        record = db.query(ShortenedURL).filter_by(short_code=code).first()
        assert record is None
