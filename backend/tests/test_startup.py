"""Production safety checks run at startup, before any database access."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app


@pytest.mark.parametrize("secret_key", [
    "your-secret-key-here-change-this-in-production",
    "too-short",
])
def test_production_refuses_weak_secret_key(monkeypatch, secret_key):
    monkeypatch.setattr(settings, "DEBUG", False)
    monkeypatch.setattr(settings, "SECRET_KEY", secret_key)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        with TestClient(app):
            pass
