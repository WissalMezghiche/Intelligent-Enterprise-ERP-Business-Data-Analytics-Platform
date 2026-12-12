import pytest
from fastapi.testclient import TestClient

from enterpriseiq.api.main import app, get_service
from enterpriseiq.services.platform import PlatformService


@pytest.fixture(scope="module")
def client(prepared_platform):
    get_service.__globals__["_service"] = PlatformService(auto_init=False)
    return TestClient(app)


@pytest.mark.api
@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/procurement/summary",
        "/api/v1/suppliers",
        "/api/v1/finance/summary",
        "/api/v1/finance/budget-variance",
        "/api/v1/sales/summary",
        "/api/v1/inventory/summary",
        "/api/v1/invoices/matching",
        "/api/v1/processes/variants",
        "/api/v1/processes/bottlenecks",
        "/api/v1/data-quality/results",
        "/api/v1/data-products",
        "/api/v1/models/metrics",
    ],
)
def test_read_endpoints(client, path):
    response = client.get(path)
    assert response.status_code == 200


@pytest.mark.api
def test_supplier_detail_and_risk(client):
    suppliers = client.get("/api/v1/suppliers", params={"limit": 1}).json()["items"]
    supplier_id = suppliers[0]["supplier_id"]
    assert client.get(f"/api/v1/suppliers/{supplier_id}").status_code == 200
    assert client.get(f"/api/v1/suppliers/{supplier_id}/risk").status_code == 200


@pytest.mark.api
def test_missing_supplier(client):
    assert client.get("/api/v1/suppliers/SUP-DOES-NOT-EXIST").status_code == 404
