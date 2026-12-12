"""Rule-based analytical assistant. This is not a large language model."""

from __future__ import annotations

import re
from typing import Any

from enterpriseiq.analytics import finance, inventory, procurement, sales, suppliers
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import query_df
from enterpriseiq.semantic.kpis import KPI_REGISTRY, compute_executive_kpis

FORBIDDEN = re.compile(r"\b(delete|update|insert|drop|alter|truncate|attach|copy|pragma|grant|revoke)\b", re.I)

INTENTS = [
    ("procurement_spend", ["procurement spend", "spend last month", "purchasing spend", "einkauf"]),
    ("supplier_risk", ["delivery risk", "highest risk", "supplier risk", "late delivery"]),
    ("excess_inventory", ["excess inventory", "overstock", "warehouse has the most"]),
    ("gross_margin", ["gross margin", "margin by", "profit margin"]),
    ("overdue_po", ["overdue", "purchase orders are overdue", "late purchase"]),
    ("bottlenecks", ["bottleneck", "procurement bottlenecks"]),
    ("invoice_review", ["manual review", "invoices require", "suspicious invoice"]),
    ("budget_compare", ["compare revenue and budget", "budget for", "revenue and budget"]),
    ("revenue", ["revenue", "sales last month", "total sales"]),
]


def _detect_intent(question: str) -> str:
    q = question.lower()
    for intent, keywords in INTENTS:
        if any(k in q for k in keywords):
            return intent
    return "executive_overview"


def _location_from_question(question: str) -> str | None:
    mapping = {
        "mannheim": "LOC-MA",
        "walldorf": "LOC-WD",
        "stuttgart": "LOC-ST",
        "karlsruhe": "LOC-KA",
        "rotterdam": "LOC-RT",
        "lyon": "LOC-LY",
    }
    q = question.lower()
    for name, loc in mapping.items():
        if name in q:
            return loc
    return None


def answer_question(question: str) -> dict[str, Any]:
    settings = get_settings()
    if not question or not question.strip():
        raise ValueError("Question must not be empty.")
    if len(question) > 400:
        raise ValueError("Question exceeds the maximum length of 400 characters.")
    if FORBIDDEN.search(question):
        raise ValueError("Only approved read-only analytical questions are supported.")

    intent = _detect_intent(question)
    location_id = _location_from_question(question)
    kpis = compute_executive_kpis(location_id=location_id)
    refresh = kpis.get("refresh_timestamp")
    base = {
        "intent": intent,
        "question": question,
        "assistant_type": "rule-based analytical assistant",
        "filters": {"location_id": location_id},
        "refresh_timestamp": refresh,
        "row_limit": settings.assistant_row_limit,
    }

    if intent == "procurement_spend":
        summary = procurement.spend_summary()
        return {
            **base,
            "answer": f"Procurement spend in the current analytical scope is EUR {summary['spend_eur']:,.2f}.",
            "values": summary,
            "metric_definition": KPI_REGISTRY["procurement_spend"]["definition"],
            "data_source": "gold.fact_procurement",
            "dashboard": "Procurement",
        }
    if intent == "supplier_risk":
        cards = suppliers.supplier_scorecards().head(settings.assistant_row_limit)
        risky = cards.sort_values("on_time_delivery_rate").head(5)
        names = ", ".join(risky["supplier_name"].astype(str).tolist())
        return {
            **base,
            "answer": f"The suppliers with the lowest on-time delivery rates are: {names}.",
            "values": risky.to_dict("records"),
            "metric_definition": KPI_REGISTRY["supplier_otd"]["definition"],
            "data_source": "gold.fact_supplier_performance",
            "dashboard": "Suppliers",
        }
    if intent == "excess_inventory":
        stock = inventory.stockout_and_overstock()
        over = stock[stock["overstock_flag"]].groupby("warehouse_name", as_index=False)["on_hand_qty"].sum()
        over = over.sort_values("on_hand_qty", ascending=False)
        top = over.iloc[0]["warehouse_name"] if not over.empty else "none"
        return {
            **base,
            "answer": f"The warehouse with the most excess inventory units is {top}.",
            "values": over.head(settings.assistant_row_limit).to_dict("records"),
            "metric_definition": "Excess inventory flags current on-hand quantity at or above three times the reorder point.",
            "data_source": "gold.inventory_current",
            "dashboard": "Inventory",
        }
    if intent == "gross_margin":
        by_loc = query_df(
            """
            SELECT l.location_name,
                   SUM(fs.line_amount_eur) AS revenue,
                   SUM(fs.gross_profit_eur) AS gross_profit,
                   SUM(fs.gross_profit_eur) / NULLIF(SUM(fs.line_amount_eur),0) AS gross_margin
            FROM gold.fact_sales fs
            JOIN gold.dim_location l ON fs.location_id = l.location_id
            GROUP BY 1
            ORDER BY gross_margin DESC
            """
        )
        return {
            **base,
            "answer": f"Enterprise gross margin is {kpis['gross_margin']:.1%}. Location margins are listed in the values table.",
            "values": by_loc.to_dict("records"),
            "metric_definition": KPI_REGISTRY["gross_margin"]["definition"],
            "data_source": "gold.fact_sales",
            "dashboard": "Finance",
        }
    if intent == "overdue_po":
        overdue = query_df(
            """
            SELECT purchase_order_id, supplier_id, promised_date, status, order_amount_eur
            FROM silver.purchase_orders
            WHERE status = 'Open' AND promised_date < CURRENT_DATE
            ORDER BY promised_date
            LIMIT ?
            """,
            [settings.assistant_row_limit],
        )
        return {
            **base,
            "answer": f"{len(overdue)} open purchase orders are past their promised date in the returned result set.",
            "values": overdue.to_dict("records"),
            "metric_definition": "Open purchase orders whose promised date is earlier than the current date.",
            "data_source": "silver.purchase_orders",
            "dashboard": "Procurement",
        }
    if intent == "bottlenecks":
        bottlenecks = query_df("SELECT * FROM gold.p2p_bottlenecks ORDER BY bottleneck_score DESC LIMIT 10")
        top = bottlenecks.iloc[0].to_dict() if not bottlenecks.empty else {}
        answer = (
            f"The main procurement bottleneck is {top.get('source')} -> {top.get('target')}."
            if top
            else "No procurement bottlenecks were computed."
        )
        return {
            **base,
            "answer": answer,
            "values": bottlenecks.to_dict("records"),
            "metric_definition": "Bottleneck score equals average waiting hours multiplied by directly-follows frequency.",
            "data_source": "gold.p2p_bottlenecks",
            "dashboard": "Process Mining",
        }
    if intent == "invoice_review":
        review = query_df(
            """
            SELECT invoice_id, invoice_number, supplier_id, status, explanations
            FROM gold.invoice_match_results
            WHERE status <> 'Matched'
            LIMIT ?
            """,
            [settings.assistant_row_limit],
        )
        return {
            **base,
            "answer": f"{len(review)} invoices in the returned set require review based on three-way matching.",
            "values": review.to_dict("records"),
            "metric_definition": "Invoices classified as unmatched, discrepant, duplicate, or manual review.",
            "data_source": "gold.invoice_match_results",
            "dashboard": "AI Risk Center",
        }
    if intent == "budget_compare":
        loc_name = location_id or "enterprise"
        variance = finance.budget_variance()
        return {
            **base,
            "answer": (
                f"Revenue is EUR {kpis['total_revenue']:,.2f}. "
                f"Operating budget is EUR {kpis['budget_amount']:,.2f} and actual operating expense is EUR {kpis['operating_expense']:,.2f} "
                f"for scope {loc_name}."
            ),
            "values": {
                "revenue": kpis["total_revenue"],
                "budget": kpis["budget_amount"],
                "actual_opex": kpis["operating_expense"],
                "variance": kpis["budget_variance"],
                "sample_cost_centers": variance.head(10).to_dict("records"),
            },
            "metric_definition": "Budget versus actual compares allocated operating budget with posted operating expenses.",
            "data_source": "silver.budgets, gold.fact_finance, gold.fact_sales",
            "dashboard": "Finance",
        }
    if intent == "revenue":
        summary = sales.sales_summary()
        return {
            **base,
            "answer": f"Total revenue is EUR {summary['revenue']:,.2f}.",
            "values": summary,
            "metric_definition": KPI_REGISTRY["total_revenue"]["definition"],
            "data_source": "gold.fact_sales",
            "dashboard": "Sales",
        }

    return {
        **base,
        "answer": (
            f"Revenue is EUR {kpis['total_revenue']:,.2f}, procurement spend is EUR {kpis['procurement_spend']:,.2f}, "
            f"and gross margin is {kpis['gross_margin']:.1%}."
        ),
        "values": kpis,
        "metric_definition": "Executive overview uses the governed KPI registry.",
        "data_source": "semantic KPI registry",
        "dashboard": "Executive Overview",
    }
