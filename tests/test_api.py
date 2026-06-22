import pytest
from fastapi.testclient import TestClient

from app.database.database import init_db
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    yield


class TestHealth:
    def test_health_returns_json(self):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "status" in data
        assert "checks" in data

    def test_health_contains_checks(self):
        resp = client.get("/api/health")
        checks = resp.json()["checks"]
        assert "database" in checks
        assert "openai" in checks
        assert "smtp" in checks


class TestContact:
    VALID_PAYLOAD = {
        "name": "John Doe",
        "email": "john@example.com",
        "phone": "+7 999 123-45-67",
        "comment": "I have a question about your services. Can you help?",
    }

    def test_successful_request(self):
        resp = client.post("/api/contact", json=self.VALID_PAYLOAD)
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "request_id" in data["data"]
        assert data["data"]["sentiment"] in ("positive", "neutral", "negative")
        assert data["data"]["category"] in (
            "bug", "feature", "question", "complaint", "other"
        )
        assert len(data["data"]["reply"]) > 0

    def test_missing_name(self):
        payload = self.VALID_PAYLOAD.copy()
        payload.pop("name")
        resp = client.post("/api/contact", json=payload)
        assert resp.status_code == 422

    def test_invalid_email(self):
        payload = self.VALID_PAYLOAD.copy()
        payload["email"] = "not-an-email"
        resp = client.post("/api/contact", json=payload)
        assert resp.status_code == 422

    def test_short_comment(self):
        payload = self.VALID_PAYLOAD.copy()
        payload["comment"] = "Hi"
        resp = client.post("/api/contact", json=payload)
        assert resp.status_code == 422

    def test_long_name(self):
        payload = self.VALID_PAYLOAD.copy()
        payload["name"] = "A" * 200
        resp = client.post("/api/contact", json=payload)
        assert resp.status_code == 422


class TestMetrics:
    def test_metrics_returns_counts(self):
        resp = client.get("/api/metrics")
        assert resp.status_code == 200
        data = resp.json()
        assert data["success"] is True
        assert "total_requests" in data["data"]
        assert "by_category" in data["data"]
        assert "by_sentiment" in data["data"]
