from fastapi.testclient import TestClient

from itsor.main import app


client = TestClient(app)


def test_metrics_endpoint_returns_prometheus_text_payload():
    response = client.get("/metrics")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")

    body = response.text
    assert "# HELP itsor_api_up API health state (1=up)" in body
    assert "# TYPE itsor_api_up gauge" in body
    assert "itsor_api_up 1" in body
    assert "# HELP itsor_api_uptime_seconds Process uptime in seconds" in body
    assert "# TYPE itsor_api_uptime_seconds counter" in body
    assert "# HELP itsor_tasks_total Number of tracked tasks" in body
    assert "# TYPE itsor_tasks_total gauge" in body
