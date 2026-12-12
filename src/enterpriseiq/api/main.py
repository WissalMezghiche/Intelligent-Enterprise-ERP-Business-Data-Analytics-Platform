"""FastAPI application for EnterpriseIQ analytical endpoints."""

from __future__ import annotations

from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse

from enterpriseiq.api.schemas import (
    AssistantQuery,
    AssistantResponse,
    ErrorResponse,
    HealthResponse,
    KPIResponse,
)
from enterpriseiq.config.logging import configure_logging, get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.services.platform import PlatformService

configure_logging()
logger = get_logger(__name__)

app = FastAPI(
    title="EnterpriseIQ API",
    version="1.0.0",
    description="Read-only analytical API for the EnterpriseIQ platform. All data is synthetic.",
)

_service: PlatformService | None = None


def get_service() -> PlatformService:
    global _service
    if _service is None:
        _service = PlatformService(auto_init=True)
    return _service


@app.exception_handler(ValueError)
async def value_error_handler(_, exc: ValueError):
    return JSONResponse(status_code=400, content=ErrorResponse(error="validation_error", detail=str(exc)).model_dump())


@app.exception_handler(Exception)
async def generic_error_handler(_, exc: Exception):
    logger.exception("Unhandled API error")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="internal_error", detail="An unexpected error occurred.", code="internal_error").model_dump(),
    )


def _records(df) -> list[dict[str, Any]]:
    return df.where(df.notna(), None).to_dict("records")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    payload = get_service().health()
    return HealthResponse(**payload)


@app.get("/api/v1/kpis", response_model=KPIResponse)
def kpis(
    location_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> KPIResponse:
    return KPIResponse(**get_service().kpis(location_id, date_from, date_to))


@app.get("/api/v1/procurement/summary")
def procurement_summary() -> dict[str, Any]:
    return get_service().procurement_summary()


@app.get("/api/v1/procurement/orders")
def procurement_orders(
    status: str | None = None,
    supplier_id: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    sort: str = "order_date",
) -> dict[str, Any]:
    df = get_service().procurement_orders(status, supplier_id, limit, offset)
    if sort in df.columns:
        df = df.sort_values(sort, ascending=False)
    return {"items": _records(df), "limit": limit, "offset": offset, "count": int(len(df))}


@app.get("/api/v1/suppliers")
def suppliers(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    df = get_service().suppliers().iloc[offset : offset + limit]
    return {"items": _records(df), "limit": limit, "offset": offset, "count": int(len(df))}


@app.get("/api/v1/suppliers/{supplier_id}")
def supplier_detail(supplier_id: str) -> dict[str, Any]:
    payload = get_service().supplier(supplier_id)
    if not payload["master"]:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return payload


@app.get("/api/v1/suppliers/{supplier_id}/risk")
def supplier_risk(supplier_id: str) -> dict[str, Any]:
    payload = get_service().supplier_risk(supplier_id)
    if payload.get("found") is False:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return payload


@app.get("/api/v1/finance/summary")
def finance_summary() -> dict[str, Any]:
    return get_service().finance_summary()


@app.get("/api/v1/finance/budget-variance")
def budget_variance(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0)) -> dict[str, Any]:
    df = get_service().budget_variance().iloc[offset : offset + limit]
    return {"items": _records(df), "limit": limit, "offset": offset}


@app.get("/api/v1/sales/summary")
def sales_summary() -> dict[str, Any]:
    return get_service().sales_summary()


@app.get("/api/v1/inventory/summary")
def inventory_summary() -> dict[str, Any]:
    return get_service().inventory_summary()


@app.get("/api/v1/invoices/matching")
def invoice_matching(
    status: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    df = get_service().invoice_matching(status, limit, offset)
    return {"items": _records(df), "limit": limit, "offset": offset, "count": int(len(df))}


@app.get("/api/v1/processes/variants")
def process_variants(process_type: str = Query("P2P", pattern="^(P2P|O2C)$")) -> dict[str, Any]:
    df = get_service().process_variants(process_type)
    return {"process_type": process_type, "items": _records(df)}


@app.get("/api/v1/processes/bottlenecks")
def process_bottlenecks(process_type: str = Query("P2P", pattern="^(P2P|O2C)$")) -> dict[str, Any]:
    df = get_service().process_bottlenecks(process_type)
    return {"process_type": process_type, "items": _records(df)}


@app.get("/api/v1/data-quality/results")
def data_quality() -> dict[str, Any]:
    df = get_service().data_quality()
    return {"items": _records(df)}


@app.get("/api/v1/data-products")
def data_products(search: str | None = None) -> dict[str, Any]:
    df = get_service().data_products(search)
    return {"items": _records(df)}


@app.get("/api/v1/models/metrics")
def model_metrics() -> dict[str, Any]:
    df = get_service().model_metrics()
    return {"items": _records(df)}


@app.post("/api/v1/assistant/query", response_model=AssistantResponse)
def assistant_query(payload: AssistantQuery) -> AssistantResponse:
    result = get_service().assistant(payload.question)
    return AssistantResponse(**result)


def run() -> None:
    settings = get_settings()
    uvicorn.run("enterpriseiq.api.main:app", host=settings.api_host, port=settings.api_port, reload=False)
