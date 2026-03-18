from fastapi.testclient import TestClient

from itsor.api.deps import get_current_user
from itsor.api.routes.platform import get_activity_log_store, get_audit_events_store
from itsor.main import app


def _fake_current_user() -> dict[str, str]:
    return {"id": "test-user", "email": "test@example.com"}


def test_audit_endpoint_filters_by_resource_and_id() -> None:
    app.dependency_overrides[get_current_user] = _fake_current_user
    get_audit_events_store().clear()
    get_activity_log_store().clear()
    client = TestClient(app)

    try:
        device_create = client.post("/devices", json={"name": "Router-1", "data": {"ip": "10.0.0.1"}})
        site_create = client.post("/sites", json={"name": "HQ", "data": {"city": "Boston"}})

        assert device_create.status_code == 201
        assert site_create.status_code == 201

        device_id = device_create.json()["id"]

        by_resource = client.get("/audit", params={"resource": "device"})
        assert by_resource.status_code == 200
        resource_payload = by_resource.json()
        assert resource_payload["count"] >= 1
        assert all(item["resource"] == "device" for item in resource_payload["items"])

        by_resource_and_id = client.get("/audit", params={"resource": "device", "id": device_id})
        assert by_resource_and_id.status_code == 200
        filtered_payload = by_resource_and_id.json()

        assert filtered_payload["count"] == 1
        assert filtered_payload["items"][0]["id"] == device_id
        assert filtered_payload["items"][0]["resource"] == "device"
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        get_audit_events_store().clear()
        get_activity_log_store().clear()


def test_activity_endpoint_returns_recent_items_with_limit() -> None:
    app.dependency_overrides[get_current_user] = _fake_current_user
    get_audit_events_store().clear()
    get_activity_log_store().clear()
    client = TestClient(app)

    try:
        create_response = client.post("/devices", json={"name": "Switch-1", "data": {"model": "2960"}})
        assert create_response.status_code == 201

        device_id = create_response.json()["id"]
        patch_response = client.patch(
            f"/devices/{device_id}",
            json={"name": "Switch-1A", "data": {"model": "2960X"}},
        )
        assert patch_response.status_code == 200

        response = client.get("/activity", params={"limit": 1})
        assert response.status_code == 200

        payload = response.json()
        assert payload["count"] == 1
        assert len(payload["items"]) == 1

        latest = payload["items"][0]
        assert latest["resource"] == "device"
        assert latest["id"] == device_id
        assert latest["event"] == "device.patch"
        assert "timestamp" in latest
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        get_audit_events_store().clear()
        get_activity_log_store().clear()
