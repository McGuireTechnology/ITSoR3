from fastapi.testclient import TestClient
from fastapi import FastAPI

from itsor.api.routes.search import router as search_router


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(search_router)
    return TestClient(app)


def test_search_endpoint_returns_global_result_buckets():
    response = _client().get("/search", params={"q": "switch"})

    assert response.status_code == 200
    assert response.json() == {
        "devices": [],
        "users": [],
        "sites": [],
    }
