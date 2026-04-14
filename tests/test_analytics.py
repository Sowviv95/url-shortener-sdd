"""
Tests for GET /api/v1/analytics/{short_code}.

Covers:
  - GHK-SHORT-008: Retrieve analytics for a short URL
  - REQ-SHORT-011: Analytics retrieval endpoint
  - REQ-SHORT-008: Click count in analytics
  - REQ-SHORT-009: Last accessed in analytics
  - REQ-SHORT-010: Referrer breakdown in analytics
  - REQ-SHORT-014: Error response for not found
"""

from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# GHK-SHORT-008: Retrieve analytics for a short URL
# ---------------------------------------------------------------------------

class TestAnalyticsRetrieval:
    """GHK-SHORT-008: Retrieve click analytics for a shortened URL."""

    def test_analytics_returns_200(self, client, seed_url):
        """REQ-SHORT-011: Valid short code returns HTTP 200."""
        seed_url("ana001", "https://www.example.com/analytics")
        resp = client.get("/api/v1/analytics/ana001")
        assert resp.status_code == 200

    def test_analytics_contains_required_fields(self, client, seed_url):
        """REQ-SHORT-011: Response includes all required fields."""
        seed_url("ana002", "https://www.example.com/fields", click_count=5)
        resp = client.get("/api/v1/analytics/ana002")
        body = resp.json()
        assert body["short_code"] == "ana002"
        assert body["original_url"] == "https://www.example.com/fields"
        assert "created_at" in body
        assert body["click_count"] == 5
        assert "last_accessed" in body
        assert "referrers" in body

    def test_analytics_click_count(self, client, seed_url):
        """REQ-SHORT-008: click_count reflects stored value."""
        seed_url("ana003", "https://www.example.com/count", click_count=42)
        resp = client.get("/api/v1/analytics/ana003")
        assert resp.json()["click_count"] == 42

    def test_analytics_last_accessed_null_when_never_accessed(self, client, seed_url):
        """REQ-SHORT-009: last_accessed is null if never accessed."""
        seed_url("ana004", "https://www.example.com/never")
        resp = client.get("/api/v1/analytics/ana004")
        assert resp.json()["last_accessed"] is None

    def test_analytics_last_accessed_after_redirect(self, client, seed_url):
        """REQ-SHORT-009: last_accessed is set after redirect."""
        seed_url("ana005", "https://www.example.com/accessed")
        client.get("/ana005")  # trigger redirect
        resp = client.get("/api/v1/analytics/ana005")
        assert resp.json()["last_accessed"] is not None

    def test_analytics_referrer_breakdown(self, client, seed_url, seed_referrer):
        """REQ-SHORT-010: Referrers returned as aggregated list."""
        record = seed_url("ana006", "https://www.example.com/refs")
        seed_referrer(record.id, "https://twitter.com", count=30)
        seed_referrer(record.id, None, count=12)
        resp = client.get("/api/v1/analytics/ana006")
        referrers = resp.json()["referrers"]
        assert len(referrers) == 2
        twitter = next(r for r in referrers if r["referrer"] == "https://twitter.com")
        direct = next(r for r in referrers if r["referrer"] is None)
        assert twitter["count"] == 30
        assert direct["count"] == 12

    def test_analytics_empty_referrers(self, client, seed_url):
        """REQ-SHORT-010: Referrers list is empty when no clicks recorded."""
        seed_url("ana007", "https://www.example.com/empty-refs")
        resp = client.get("/api/v1/analytics/ana007")
        assert resp.json()["referrers"] == []

    def test_analytics_does_not_include_is_active(self, client, seed_url):
        """CR-006: is_active removed from response — not in API contract spec."""
        seed_url("anaXXX", "https://www.example.com/active")
        resp = client.get("/api/v1/analytics/anaXXX")
        assert "is_active" not in resp.json()


# ---------------------------------------------------------------------------
# Analytics — not found
# ---------------------------------------------------------------------------

class TestAnalyticsNotFound:
    """REQ-SHORT-011: Non-existent short code returns 404."""

    def test_analytics_not_found_returns_404(self, client):
        """REQ-SHORT-014: Error response for missing short code."""
        resp = client.get("/api/v1/analytics/nonexist")
        assert resp.status_code == 404
        assert resp.json()["error"]["code"] == "NOT_FOUND"
