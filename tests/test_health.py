"""
Tests for GET /health endpoint.

Covers:
  - NFR-SHORT-007: Health check returns HTTP 200.
"""


class TestHealthCheck:
    """NFR-SHORT-007: Health check endpoint."""

    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_returns_healthy_status(self, client):
        resp = client.get("/health")
        assert resp.json() == {"status": "healthy"}
