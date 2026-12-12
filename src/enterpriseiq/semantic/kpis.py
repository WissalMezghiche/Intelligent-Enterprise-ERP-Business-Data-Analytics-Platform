"""Governed KPI registry used by dashboards, APIs, and the assistant."""

from __future__ import annotations

from typing import Any

import pandas as pd

from enterpriseiq.database.connection import query_df
from enterpriseiq.quality.engine import compute_quality_score

KPI_REGISTRY: dict[str, dict[str, str]] = {
    "total_revenue": {
        "name": "Total revenue",
        "definition": "Sum of sales order line amounts excluding cancelled orders.",
        "formula": "SUM(gold.fact_sales.line_amount_eur)",
        "unit": "EUR",
        "grain": "enterprise / filter context",
        "source": "gold.fact_sales",
    },
    "procurement_spend": {
        "name": "Total procurement spend",
        "definition": "Sum of purchase order item amounts in EUR.",
        "formula": "SUM(gold.fact_procurement.line_amount_eur)",
        "unit": "EUR",
        "grain": "enterprise / filter context",
        "source": "gold.fact_procurement",
    },
    "gross_profit": {
        "name": "Gross profit",
        "definition": "Revenue minus standard cost of quantities ordered on non-cancelled sales.",
        "formula": "SUM(gross_profit_eur)",
        "unit": "EUR",
        "grain": "enterprise / filter context",
        "source": "gold.fact_sales",
    },
    "gross_margin": {
        "name": "Gross margin",
        "definition": "Gross profit divided by revenue.",
        "formula": "gross_profit / total_revenue",
        "unit": "ratio",
        "grain": "enterprise / filter context",
        "source": "gold.fact_sales",
    },
    "inventory_value": {
        "name": "Inventory value",
        "definition": "Current on-hand quantity times average unit cost, derived from movements.",
        "formula": "SUM(gold.inventory_current.inventory_value_eur)",
        "unit": "EUR",
        "grain": "material-warehouse current balance",
        "source": "gold.inventory_current",
    },
    "open_purchase_orders": {
        "name": "Open purchase orders",
        "definition": "Count of purchase orders with status Open.",
        "formula": "COUNT purchase orders WHERE status = Open",
        "unit": "count",
        "grain": "purchase order",
        "source": "silver.purchase_orders",
    },
    "supplier_otd": {
        "name": "Supplier on-time delivery rate",
        "definition": "Share of received purchase order items delivered on or before the promised date.",
        "formula": "AVG(on_time_flag) WHERE receipt_date IS NOT NULL",
        "unit": "ratio",
        "grain": "purchase order item",
        "source": "gold.fact_procurement",
    },
    "overdue_invoices": {
        "name": "Overdue invoices",
        "definition": "Open supplier invoices with due date before the latest posting date.",
        "formula": "COUNT invoices WHERE status <> Rejected AND due_date < max posting date AND unpaid",
        "unit": "count",
        "grain": "supplier invoice",
        "source": "silver.supplier_invoices",
    },
    "data_quality_score": {
        "name": "Enterprise data quality score",
        "definition": "Weighted pass rate across completeness, uniqueness, validity, consistency, referential integrity, and timeliness.",
        "formula": "sum(weight_d * pass_rate_d)",
        "unit": "ratio",
        "grain": "enterprise",
        "source": "quality.results",
    },
}


def kpi_definition(kpi_id: str) -> dict[str, str]:
    if kpi_id not in KPI_REGISTRY:
        raise KeyError(kpi_id)
    return KPI_REGISTRY[kpi_id]


def _filter_clause(location_id: str | None, date_from: str | None, date_to: str | None, date_col: str) -> tuple[str, list[Any]]:
    clauses = []
    params: list[Any] = []
    if location_id and location_id != "All":
        clauses.append("location_id = ?")
        params.append(location_id)
    if date_from:
        clauses.append(f"{date_col} >= ?")
        params.append(date_from)
    if date_to:
        clauses.append(f"{date_col} <= ?")
        params.append(date_to)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def compute_executive_kpis(
    location_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    sales_where, sales_params = _filter_clause(location_id, date_from, date_to, "order_date")
    proc_where, proc_params = _filter_clause(location_id, date_from, date_to, "order_date")
    sales = query_df(
        f"SELECT COALESCE(SUM(line_amount_eur),0) AS revenue, COALESCE(SUM(gross_profit_eur),0) AS gross_profit FROM gold.fact_sales{sales_where}",
        sales_params,
    )
    spend = query_df(
        f"SELECT COALESCE(SUM(line_amount_eur),0) AS spend FROM gold.fact_procurement{proc_where}",
        proc_params,
    )
    opex = query_df(
        "SELECT COALESCE(SUM(expense_eur),0) AS opex FROM gold.fact_finance WHERE account_code LIKE '6%'"
    )
    inventory = query_df("SELECT COALESCE(SUM(inventory_value_eur),0) AS inventory_value FROM gold.inventory_current")
    open_po = query_df("SELECT COUNT(*) AS n FROM silver.purchase_orders WHERE status = 'Open'")
    otd = query_df(
        "SELECT AVG(on_time_flag) AS otd FROM gold.fact_procurement WHERE receipt_date IS NOT NULL"
    )
    overdue = query_df(
        """
        SELECT COUNT(*) AS n
        FROM silver.supplier_invoices i
        LEFT JOIN silver.supplier_payments p ON i.invoice_id = p.invoice_id
        WHERE p.payment_id IS NULL
          AND i.status <> 'Rejected'
          AND i.due_date < (SELECT MAX(posting_date) FROM silver.general_ledger_entries)
        """
    )
    budget = query_df("SELECT COALESCE(SUM(budget_amount_eur),0) AS budget FROM silver.budgets")
    actual_opex = float(opex.iloc[0]["opex"])
    quality = query_df("SELECT * FROM quality.results")
    revenue = float(sales.iloc[0]["revenue"])
    gross_profit = float(sales.iloc[0]["gross_profit"])
    ar = query_df(
        """
        SELECT COALESCE(SUM(net_amount_eur),0) AS ar
        FROM silver.customer_invoices
        WHERE status = 'Open'
        """
    )
    ap = query_df(
        """
        SELECT COALESCE(SUM(i.net_amount_eur),0) AS ap
        FROM silver.supplier_invoices i
        LEFT JOIN silver.supplier_payments p ON i.invoice_id = p.invoice_id
        WHERE p.payment_id IS NULL AND i.status <> 'Rejected'
        """
    )
    refresh = query_df("SELECT MAX(finished_at) AS ts FROM meta.pipeline_runs WHERE status = 'SUCCESS'")
    return {
        "total_revenue": revenue,
        "procurement_spend": float(spend.iloc[0]["spend"]),
        "gross_profit": gross_profit,
        "gross_margin": (gross_profit / revenue) if revenue else 0.0,
        "operating_expense": actual_opex,
        "inventory_value": float(inventory.iloc[0]["inventory_value"]),
        "open_purchase_orders": int(open_po.iloc[0]["n"]),
        "supplier_otd": float(otd.iloc[0]["otd"] or 0),
        "overdue_invoices": int(overdue.iloc[0]["n"]),
        "working_capital": float(ar.iloc[0]["ar"]) + float(inventory.iloc[0]["inventory_value"]) - float(ap.iloc[0]["ap"]),
        "budget_amount": float(budget.iloc[0]["budget"]),
        "budget_variance": float(budget.iloc[0]["budget"]) - actual_opex,
        "data_quality_score": compute_quality_score(quality) if not quality.empty else 0.0,
        "accounts_receivable": float(ar.iloc[0]["ar"]),
        "accounts_payable": float(ap.iloc[0]["ap"]),
        "refresh_timestamp": None if refresh.empty else str(refresh.iloc[0]["ts"]),
        "filters": {"location_id": location_id, "date_from": date_from, "date_to": date_to},
    }


def persist_kpi_registry() -> None:
    from enterpriseiq.database.connection import get_connection

    rows = []
    for kpi_id, meta in KPI_REGISTRY.items():
        rows.append(
            {
                "kpi_id": kpi_id,
                "kpi_name": meta["name"],
                "definition": meta["definition"],
                "formula": meta["formula"],
                "grain": meta["grain"],
                "unit": meta["unit"],
                "owner": "Finance Controlling" if "revenue" in kpi_id or "margin" in kpi_id or "budget" in kpi_id else "Enterprise Analytics",
                "source_tables": meta["source"],
            }
        )
    df = pd.DataFrame(rows)
    with get_connection(read_only=False) as conn:
        conn.execute("DELETE FROM governance.kpi_registry")
        conn.register("kpi_df", df)
        conn.execute("INSERT INTO governance.kpi_registry SELECT * FROM kpi_df")
        conn.unregister("kpi_df")
