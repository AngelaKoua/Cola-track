"""Access control on protected routes. No database needed: auth fails before any query."""
import asyncio

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.models.user import User
from app.routers.auth import require_manager

# No context manager: the lifespan (table creation, background jobs) is not started
client = TestClient(app)


@pytest.mark.parametrize("method, url", [
    ("GET", "/api/technicians"),
    ("GET", "/api/technicians/stats/summary"),
    ("POST", "/api/technicians"),
    ("PATCH", "/api/technicians/1"),
    ("DELETE", "/api/technicians/1"),
    ("POST", "/admin/run-dw-etl"),
    ("GET", "/api/users/list"),
])
def test_protected_routes_reject_missing_token(method, url):
    assert client.request(method, url).status_code == 401


def test_forged_token_is_rejected():
    response = client.get("/api/users/list", headers={"Authorization": "Bearer forged.token.value"})
    assert response.status_code == 401


def test_require_manager_allows_manager():
    manager = User(username="boss", role="manager", is_active=True)
    assert asyncio.run(require_manager(manager)) is manager


def test_require_manager_rejects_technician():
    technician = User(username="tech", role="technician", is_active=True)
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(require_manager(technician))
    assert exc_info.value.status_code == 403
