from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi.testclient import TestClient

from itsor.api.apps.oscal import app as oscal_app
from itsor.api.deps import get_current_user
from itsor.main import app


def _fake_current_user() -> dict[str, str]:
    return {"id": "test-user", "email": "test@example.com"}


def _catalog_json(version: str) -> str:
    return f"""{{
  \"catalog\": {{
    \"uuid\": \"{uuid4()}\",
    \"metadata\": {{
      \"title\": \"Imported Catalog\",
      \"last-modified\": \"{datetime.now(UTC).isoformat()}\",
      \"version\": \"{version}\",
      \"oscal-version\": \"1.1.3\"
    }}
  }}
}}"""


def test_oscal_imports_create_and_reprocess() -> None:
    app.dependency_overrides[get_current_user] = _fake_current_user
    oscal_app.dependency_overrides[get_current_user] = _fake_current_user
    client = TestClient(app)

    try:
        create_response = client.post(
            "/oscal/imports/catalog",
            json={
                "source_filename": "cis-controls.json",
                "source_content": _catalog_json("8.1"),
                "title": "CIS Controls",
            },
        )
        assert create_response.status_code == 201
        created = create_response.json()

        import_record = created["import_record"]
        import_id = import_record["id"]
        document_id = import_record["imported_document_id"]
        assert import_record["document_type"] == "catalog"
        assert import_record["source_format"] == "json"
        assert import_record["status"] == "processed"
        assert document_id is not None

        list_response = client.get("/oscal/imports/")
        assert list_response.status_code == 200
        listed = list_response.json()
        assert any(item["id"] == import_id for item in listed)

        reprocess_response = client.post(f"/oscal/imports/{import_id}/reprocess")
        assert reprocess_response.status_code == 200
        reprocessed = reprocess_response.json()
        assert reprocessed["import_record"]["id"] == import_id
        assert reprocessed["import_record"]["imported_document_id"] == document_id
        assert reprocessed["import_record"]["status"] == "processed"
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        oscal_app.dependency_overrides.pop(get_current_user, None)
