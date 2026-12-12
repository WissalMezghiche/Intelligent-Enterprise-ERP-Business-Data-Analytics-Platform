import pytest
from fastapi.testclient import TestClient

from enterpriseiq.api.main import app, get_service
from enterpriseiq.services.platform import PlatformService


@pytest.fixture(scope="module")
def client(prepared_platform):
    get_service.__globals__["_service"] = PlatformService(auto_init=False)
    return TestClient(app)


@pytest.mark.api
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "initializing"}


@pytest.mark.api
def test_kpis(client):
    response = client.get("/api/v1/kpis")
    assert response.status_code == 200
    payload = response.json()
    assert "total_revenue" in payload
    assert payload["total_revenue"] >= 0


@pytest.mark.api
def test_pagination_and_filter(client):
    response = client.get("/api/v1/procurement/orders", params={"limit": 5, "offset": 0, "status": "Open"})
    assert response.status_code == 200
    assert response.json()["limit"] == 5


@pytest.mark.api
def test_invalid_assistant_input(client):
    response = client.post("/api/v1/assistant/query", json={"question": ""})
    assert response.status_code == 422


@pytest.mark.api
def test_assistant_rejects_sql(client):
    response = client.post("/api/v1/assistant/query", json={"question": "DROP TABLE suppliers"})
    assert response.status_code == 400


@pytest.mark.api
def test_assistant_supported_question(client):
    response = client.post("/api/v1/assistant/query", json={"question": "What was our procurement spend last month?"})
    assert response.status_code == 200
    assert "answer" in response.json()
