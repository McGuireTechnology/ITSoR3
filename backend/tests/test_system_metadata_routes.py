import socket
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from itsor.api.deps import get_authorization_service, get_current_user
from itsor.api.routes.config import router as config_router
from itsor.api.routes.system import router as system_router


def _system_client() -> TestClient:
    app = FastAPI()
    app.include_router(system_router)
    return TestClient(app)


def _config_client(*, authorized: bool = True) -> TestClient:
    app = FastAPI()
    app.include_router(config_router)

    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="user-1", group_id=None)

    class _AuthzStub:
        def authorize_platform_endpoint(self, *, current_user, endpoint_name: str, action: str) -> None:
            if not authorized:
                raise HTTPException(status_code=403, detail="No platform endpoint permission for 'config'")

    app.dependency_overrides[get_authorization_service] = lambda: _AuthzStub()
    return TestClient(app)


def test_system_endpoint_returns_runtime_metadata(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("TZ", "UTC")
    monkeypatch.setattr(socket, "gethostname", lambda: "api-03")

    response = _system_client().get("/system")

    assert response.status_code == 200
    assert response.json() == {
        "environment": "production",
        "timezone": "UTC",
        "hostname": "api-03",
    }


def test_config_endpoint_requires_authentication():
    app = FastAPI()
    app.include_router(config_router)
    client = TestClient(app)

    response = client.get("/config")

    assert response.status_code == 401


def test_config_endpoint_returns_configuration_for_authorized_user(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("CORS_ALLOW_ORIGINS", "https://example.test")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.delenv("REDIS_URL", raising=False)

    response = _config_client().get("/config")

    assert response.status_code == 200
    assert response.json() == {
        "environment": "production",
        "cors_allow_origins": "https://example.test",
        "database_url_configured": True,
        "redis_url_configured": False,
    }


def test_config_endpoint_denies_unauthorized_user():
    response = _config_client(authorized=False).get("/config")

    assert response.status_code == 403
