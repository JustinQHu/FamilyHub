from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


def test_backend_requires_key_except_health(monkeypatch):
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "expected-key")
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/account").status_code == 401
        assert client.post("/api/auth/login", json={}).status_code == 401
        assert client.get("/docs").status_code == 401
        assert client.get("/openapi.json").status_code == 401
        assert client.get("/openapi.json", headers={"X-FamilyHub-API-Key": "wrong"}).status_code == 401
        assert client.get("/openapi.json", headers={"X-FamilyHub-API-Key": "expected-key"}).status_code == 200


def test_missing_backend_key_fails_closed(monkeypatch):
    monkeypatch.setattr(settings, "BACKEND_API_KEY", "")
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/account", headers={"X-FamilyHub-API-Key": "anything"}).status_code == 503
