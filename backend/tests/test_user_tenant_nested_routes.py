from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from itsor.api.deps import get_current_user, get_user_tenant_use_cases
from itsor.api.routes.tenant import router as tenant_router
from itsor.api.routes.users import router as user_router


class _UserTenantUseCasesStub:
    def __init__(self):
        self._rows = [
            SimpleNamespace(id="ut-1", user_id="u-1", tenant_id="t-1"),
            SimpleNamespace(id="ut-2", user_id="u-1", tenant_id="t-2"),
            SimpleNamespace(id="ut-3", user_id="u-2", tenant_id="t-1"),
        ]

    def list_user_tenants(self):
        return list(self._rows)

    def get_user_tenant(self, user_tenant_id):
        user_tenant_id = str(user_tenant_id)
        for row in self._rows:
            if row.id == user_tenant_id:
                return row
        return None

    def create_user_tenant(self, user_id, tenant_id):
        row = SimpleNamespace(
            id=f"ut-{len(self._rows) + 1}",
            user_id=str(user_id),
            tenant_id=str(tenant_id),
        )
        self._rows.append(row)
        return row

    def replace_user_tenant(self, user_tenant_id, user_id, tenant_id):
        row = self.get_user_tenant(user_tenant_id)
        if row is None:
            raise ValueError("User tenant link not found")
        row.user_id = str(user_id)
        row.tenant_id = str(tenant_id)
        return row

    def update_user_tenant(self, user_tenant_id, user_id=None, tenant_id=None):
        row = self.get_user_tenant(user_tenant_id)
        if row is None:
            raise ValueError("User tenant link not found")
        if user_id is not None:
            row.user_id = str(user_id)
        if tenant_id is not None:
            row.tenant_id = str(tenant_id)
        return row

    def delete_user_tenant(self, user_tenant_id):
        user_tenant_id = str(user_tenant_id)
        before = len(self._rows)
        self._rows = [row for row in self._rows if row.id != user_tenant_id]
        if len(self._rows) == before:
            raise ValueError("User tenant link not found")


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(user_router)
    app.include_router(tenant_router)

    stub = _UserTenantUseCasesStub()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="user-1", group_id=None)
    app.dependency_overrides[get_user_tenant_use_cases] = lambda: stub
    return TestClient(app)


def test_list_tenants_under_user_scope():
    response = _client().get("/users/u-1/tenants")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ["ut-1", "ut-2"]


def test_list_users_under_tenant_scope():
    response = _client().get("/tenants/t-1/users")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ["ut-1", "ut-3"]


def test_create_under_user_scope_uses_user_path_id():
    client = _client()

    response = client.post("/users/u-5/tenants", json={"tenant_id": "t-9"})

    assert response.status_code == 201
    assert response.json()["user_id"] == "u-5"
    assert response.json()["tenant_id"] == "t-9"


def test_create_under_tenant_scope_uses_tenant_path_id():
    client = _client()

    response = client.post("/tenants/t-5/users", json={"user_id": "u-9"})

    assert response.status_code == 201
    assert response.json()["user_id"] == "u-9"
    assert response.json()["tenant_id"] == "t-5"


def test_user_scoped_read_rejects_cross_scope_link():
    response = _client().get("/users/u-1/tenants/t-9")

    assert response.status_code == 404
    assert response.json()["detail"] == "User tenant link not found"


def test_tenant_scoped_delete_rejects_cross_scope_link():
    response = _client().delete("/tenants/t-2/users/u-2")

    assert response.status_code == 404
    assert response.json()["detail"] == "User tenant link not found"
