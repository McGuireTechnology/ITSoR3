import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from itsor.api.routes.version import router as version_router


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(version_router)
    return TestClient(app)


def test_version_endpoint_returns_deployment_metadata_defaults():
    response = _client().get("/version")

    assert response.status_code == 200
    payload = response.json()

    assert payload["name"] == "TruCtrl API"
    assert payload["version"] == "1.2.0"
    assert isinstance(payload["build"], str)
    assert len(payload["build"]) == 10


def test_version_endpoint_honors_environment_overrides(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("API_NAME", "TruCtrl API")
    monkeypatch.setenv("API_VERSION", "1.2.0")
    monkeypatch.setenv("BUILD_DATE", "2026-03-17")

    response = _client().get("/version")

    assert response.status_code == 200
    assert response.json() == {
        "name": "TruCtrl API",
        "version": "1.2.0",
        "build": "2026-03-17",
    }