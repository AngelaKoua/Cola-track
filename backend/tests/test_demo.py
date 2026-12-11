"""Demo mode: demo tokens are read-only. No database needed: writes are rejected before any route runs."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.routers.auth import create_access_token, is_demo_token

client = TestClient(app)

DEMO_TOKEN = create_access_token({"sub": settings.DEMO_USERNAME, "role": "manager", "demo": True})
NORMAL_TOKEN = create_access_token({"sub": "manager", "role": "manager"})


def test_demo_claim_is_detected():
    assert is_demo_token(DEMO_TOKEN)
    assert not is_demo_token(NORMAL_TOKEN)
    assert not is_demo_token("forged.token.value")


@pytest.mark.parametrize("method, url", [
    ("POST", "/api/incidents"),
    ("PUT", "/api/incidents/1"),
    ("PATCH", "/api/incidents/1/resolve"),
    ("DELETE", "/api/incidents/1"),
    ("POST", "/api/technicians"),
    ("DELETE", "/api/technicians/1"),
    ("POST", "/admin/run-dw-etl"),
    ("PUT", "/api/users/1/password"),
    ("PATCH", "/api/notifications/read-all"),
    ("DELETE", "/api/osmoseur/1"),
])
def test_demo_token_cannot_write(method, url):
    response = client.request(method, url, headers={"Authorization": f"Bearer {DEMO_TOKEN}"})
    assert response.status_code == 403
    assert "démo" in response.json()["detail"]


def test_demo_403_keeps_cors_headers():
    origin = settings.cors_origins_list[0]
    response = client.delete(
        "/api/incidents/1",
        headers={"Authorization": f"Bearer {DEMO_TOKEN}", "Origin": origin},
    )
    assert response.status_code == 403
    assert response.headers.get("access-control-allow-origin") == origin


def test_demo_login_disabled(monkeypatch):
    monkeypatch.setattr(settings, "DEMO_ENABLED", False)
    assert client.post("/token/demo").status_code == 404
