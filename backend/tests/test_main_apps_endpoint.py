from fastapi.testclient import TestClient

from itsor.main import app


client = TestClient(app)


def test_apps_endpoint_lists_active_apps_with_docs_links():
    response = client.get("/apps")

    assert response.status_code == 200
    payload = response.json()

    assert "apps" in payload
    assert isinstance(payload["apps"], list)

    apps_by_key = {item["key"]: item for item in payload["apps"]}
    assert set(apps_by_key) == {"itam", "oscal"}

    assert apps_by_key["itam"]["mount_path"] == "/itam"
    assert apps_by_key["itam"]["docs_url"] == "/itam/docs"
    assert apps_by_key["itam"]["openapi_url"] == "/itam/openapi.json"

    assert apps_by_key["oscal"]["mount_path"] == "/oscal"
    assert apps_by_key["oscal"]["docs_url"] == "/oscal/docs"
    assert apps_by_key["oscal"]["openapi_url"] == "/oscal/openapi.json"


def test_docs_page_includes_apps_menu_injection():
    response = client.get("/docs")

    assert response.status_code == 200
    assert "itsor-app-docs-links" in response.text
    assert "new URL('./apps'" in response.text
    assert "itsor-swagger-app-menu-fixed" in response.text
    assert 'href="/docs">Root API<' in response.text
    assert 'href="/apps">Apps JSON<' not in response.text


def test_health_endpoint_reports_ok_status():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_endpoint_reports_dependency_statuses():
    response = client.get("/ready")

    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] in {"ready", "degraded"}
    assert payload["database"] in {"connected", "disconnected"}
    assert payload["redis"] in {"connected", "disconnected", "not_configured"}
    assert payload["message_bus"] in {"connected", "disconnected", "not_configured"}
