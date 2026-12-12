"""Shared service layer used by Streamlit and FastAPI."""

from __future__ import annotations

from typing import Any

import pandas as pd

from enterpriseiq.analytics import finance, inventory, procurement, sales, suppliers
from enterpriseiq.assistant.engine import answer_question
from enterpriseiq.data_products.catalog import list_data_products
from enterpriseiq.database.connection import query_df, table_exists
from enterpriseiq.orchestration.bootstrap import ensure_platform_ready
from enterpriseiq.semantic.kpis import compute_executive_kpis


class PlatformService:
    def __init__(self, auto_init: bool = True) -> None:
        if auto_init:
            ensure_platform_ready()

    def health(self) -> dict[str, Any]:
        ready = table_exists("fact_sales", "gold")
        return {"status": "ok" if ready else "initializing", "warehouse_ready": ready}

    def kpis(self, location_id: str | None = None, date_from: str | None = None, date_to: str | None = None) -> dict[str, Any]:
        return compute_executive_kpis(location_id, date_from, date_to)

    def procurement_summary(self) -> dict[str, Any]:
        return procurement.spend_summary()

    def procurement_orders(self, status: str | None = None, supplier_id: str | None = None, limit: int = 50, offset: int = 0) -> pd.DataFrame:
        return procurement.purchase_orders(status, supplier_id, limit, offset)

    def suppliers(self) -> pd.DataFrame:
        return suppliers.supplier_scorecards()

    def supplier(self, supplier_id: str) -> dict[str, Any]:
        return suppliers.supplier_detail(supplier_id)

    def supplier_risk(self, supplier_id: str) -> dict[str, Any]:
        return suppliers.risk_explanation(supplier_id)

    def finance_summary(self) -> dict[str, Any]:
        return finance.finance_summary()

    def budget_variance(self) -> pd.DataFrame:
        return finance.budget_variance()

    def sales_summary(self) -> dict[str, Any]:
        return sales.sales_summary()

    def inventory_summary(self) -> dict[str, Any]:
        return inventory.inventory_summary()

    def invoice_matching(self, status: str | None = None, limit: int = 50, offset: int = 0) -> pd.DataFrame:
        clauses = []
        params: list[Any] = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        params.extend([limit, offset])
        return query_df(
            f"SELECT * FROM gold.invoice_match_results{where} ORDER BY invoice_id LIMIT ? OFFSET ?",
            params,
        )

    def process_variants(self, process_type: str = "P2P") -> pd.DataFrame:
        table = "p2p_variants" if process_type.upper() == "P2P" else "o2c_variants"
        return query_df(f"SELECT * FROM gold.{table} ORDER BY case_count DESC")

    def process_bottlenecks(self, process_type: str = "P2P") -> pd.DataFrame:
        table = "p2p_bottlenecks" if process_type.upper() == "P2P" else "o2c_bottlenecks"
        return query_df(f"SELECT * FROM gold.{table} ORDER BY bottleneck_score DESC")

    def data_quality(self) -> pd.DataFrame:
        return query_df("SELECT * FROM quality.results ORDER BY rule_id")

    def data_products(self, search: str | None = None) -> pd.DataFrame:
        return list_data_products(search)

    def model_metrics(self) -> pd.DataFrame:
        return query_df("SELECT model_id, version, trained_at, metrics_json, artifact_path FROM ml.model_registry")

    def assistant(self, question: str) -> dict[str, Any]:
        return answer_question(question)

    def locations(self) -> pd.DataFrame:
        return query_df("SELECT location_id, location_name, business_unit FROM gold.dim_location ORDER BY location_name")
