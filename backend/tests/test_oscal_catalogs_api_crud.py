from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from itsor.api.apps.oscal import app as oscal_app
from itsor.api.deps import get_current_user
from itsor.main import app


def _catalog_payload(version: str = "1.0.0") -> dict[str, object]:
    return {
        "catalog": {
            "uuid": str(uuid4()),
            "metadata": {
                "title": "Sample Catalog",
                "last-modified": datetime.now(UTC).isoformat(),
                "version": version,
                "oscal-version": "1.2.1",
            },
            "groups": [
                {
                    "id": "ac",
                    "title": "Access Control",
                    "controls": [
                        {
                            "id": "ac-1",
                            "title": "Access Control Policy",
                        }
                    ],
                }
            ],
        }
    }


def _fake_current_user() -> dict[str, str]:
    return {"id": "test-user", "email": "test@example.com"}


def test_oscal_catalogs_full_crud() -> None:
    app.dependency_overrides[get_current_user] = _fake_current_user
    oscal_app.dependency_overrides[get_current_user] = _fake_current_user
    client = TestClient(app)

    try:
        create_response = client.post(
            "/oscal/catalogs/",
            json={
                "title": "Initial Catalog",
                "content": _catalog_payload("1.0.0"),
            },
        )
        assert create_response.status_code == 201
        created = create_response.json()
        catalog_id = created["id"]
        assert created["document_type"] == "catalog"
        assert created["title"] == "Initial Catalog"

        get_response = client.get(f"/oscal/catalogs/{catalog_id}")
        assert get_response.status_code == 200
        fetched = get_response.json()
        assert fetched["id"] == catalog_id
        assert fetched["content"]["catalog"]["metadata"]["version"] == "1.0.0"

        replace_response = client.put(
            f"/oscal/catalogs/{catalog_id}",
            json={
                "title": "Updated Catalog",
                "content": _catalog_payload("2.0.0"),
            },
        )
        assert replace_response.status_code == 200
        replaced = replace_response.json()
        assert replaced["title"] == "Updated Catalog"
        assert replaced["content"]["catalog"]["metadata"]["version"] == "2.0.0"

        list_response = client.get("/oscal/catalogs/")
        assert list_response.status_code == 200
        listed = list_response.json()
        assert any(item["id"] == catalog_id for item in listed)

        delete_response = client.delete(f"/oscal/catalogs/{catalog_id}")
        assert delete_response.status_code == 204

        missing_response = client.get(f"/oscal/catalogs/{catalog_id}")
        assert missing_response.status_code == 404
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        oscal_app.dependency_overrides.pop(get_current_user, None)
