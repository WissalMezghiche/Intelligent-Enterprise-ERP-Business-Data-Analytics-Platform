"""Pydantic request and response schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    error: str
    detail: str
    code: str = "bad_request"


class HealthResponse(BaseModel):
    status: str
    warehouse_ready: bool


class Pagination(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


class AssistantQuery(BaseModel):
    question: str = Field(min_length=1, max_length=400)


class AssistantResponse(BaseModel):
    intent: str
    question: str
    answer: str
    assistant_type: str
    values: Any
    metric_definition: str
    data_source: str
    dashboard: str
    refresh_timestamp: str | None = None
    filters: dict[str, Any] = {}
    row_limit: int = 200


class KPIResponse(BaseModel):
    total_revenue: float
    procurement_spend: float
    gross_profit: float
    gross_margin: float
    operating_expense: float
    inventory_value: float
    open_purchase_orders: int
    supplier_otd: float
    overdue_invoices: int
    working_capital: float
    budget_amount: float
    budget_variance: float
    data_quality_score: float
    accounts_receivable: float
    accounts_payable: float
    refresh_timestamp: str | None = None
    filters: dict[str, Any] = {}
