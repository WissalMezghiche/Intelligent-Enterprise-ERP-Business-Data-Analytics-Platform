"""SAP-inspired mock OData endpoint. This is a simulation, not a genuine SAP system."""

from __future__ import annotations

from fastapi import FastAPI, Query

from enterpriseiq.database.connection import query_df
from enterpriseiq.orchestration.bootstrap import ensure_platform_ready

DISCLAIMER = (
    "SIMULATION ONLY: This endpoint imitates a subset of SAP OData entity sets. "
    "It is not SAP S/4HANA, SAP Datasphere, or any other genuine SAP service."
)


def create_mock_odata_app() -> FastAPI:
    app = FastAPI(title="EnterpriseIQ Mock OData Simulation", version="1.0.0")

    @app.on_event("startup")
    def _startup() -> None:
        ensure_platform_ready()

    @app.get("/odata/v1/$metadata")
    def metadata() -> dict:
        return {
            "disclaimer": DISCLAIMER,
            "entitySets": ["A_Supplier", "A_PurchaseOrder", "A_SalesOrder"],
        }

    @app.get("/odata/v1/A_Supplier")
    def suppliers(top: int = Query(50, alias="$top", ge=1, le=200)) -> dict:
        df = query_df("SELECT supplier_id AS Supplier, supplier_name AS SupplierName, country_code AS Country FROM silver.suppliers LIMIT ?", [top])
        return {"disclaimer": DISCLAIMER, "value": df.to_dict("records")}

    @app.get("/odata/v1/A_PurchaseOrder")
    def purchase_orders(top: int = Query(50, alias="$top", ge=1, le=200)) -> dict:
        df = query_df(
            "SELECT purchase_order_id AS PurchaseOrder, supplier_id AS Supplier, order_amount_eur AS NetAmount, status AS Status FROM silver.purchase_orders LIMIT ?",
            [top],
        )
        return {"disclaimer": DISCLAIMER, "value": df.to_dict("records")}

    @app.get("/odata/v1/A_SalesOrder")
    def sales_orders(top: int = Query(50, alias="$top", ge=1, le=200)) -> dict:
        df = query_df(
            "SELECT sales_order_id AS SalesOrder, customer_id AS SoldToParty, order_amount_eur AS TotalNetAmount, status AS Status FROM silver.sales_orders LIMIT ?",
            [top],
        )
        return {"disclaimer": DISCLAIMER, "value": df.to_dict("records")}

    return app


app = create_mock_odata_app()
