"""Procurement analytics queries."""

from __future__ import annotations

import pandas as pd

from enterpriseiq.database.connection import query_df


def spend_summary() -> dict:
    df = query_df(
        """
        SELECT
            COALESCE(SUM(line_amount_eur),0) AS spend_eur,
            COUNT(DISTINCT purchase_order_id) AS purchase_orders,
            AVG(actual_lead_time_days) AS avg_cycle_days,
            AVG(CASE WHEN off_contract_flag = 1 OR maverick_flag THEN 1.0 ELSE 0.0 END) AS maverick_rate,
            AVG(CASE WHEN contract_id IS NOT NULL THEN 1.0 ELSE 0.0 END) AS contract_coverage
        FROM gold.fact_procurement
        """
    )
    return df.iloc[0].to_dict()


def spend_by_supplier(limit: int = 20) -> pd.DataFrame:
    return query_df(
        """
        SELECT fp.supplier_id, s.supplier_name, SUM(fp.line_amount_eur) AS spend_eur
        FROM gold.fact_procurement fp
        JOIN gold.dim_supplier s ON fp.supplier_id = s.supplier_id
        GROUP BY 1, 2
        ORDER BY spend_eur DESC
        LIMIT ?
        """,
        [limit],
    )


def spend_by_category() -> pd.DataFrame:
    return query_df(
        """
        SELECT m.category_name, SUM(fp.line_amount_eur) AS spend_eur
        FROM gold.fact_procurement fp
        JOIN gold.dim_material m ON fp.material_id = m.material_id
        GROUP BY 1
        ORDER BY spend_eur DESC
        """
    )


def spend_by_location() -> pd.DataFrame:
    return query_df(
        """
        SELECT l.location_name, SUM(fp.line_amount_eur) AS spend_eur
        FROM gold.fact_procurement fp
        JOIN gold.dim_location l ON fp.location_id = l.location_id
        GROUP BY 1
        ORDER BY spend_eur DESC
        """
    )


def purchase_orders(status: str | None = None, supplier_id: str | None = None, limit: int = 50, offset: int = 0) -> pd.DataFrame:
    clauses = []
    params: list = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if supplier_id:
        clauses.append("supplier_id = ?")
        params.append(supplier_id)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    params.extend([limit, offset])
    return query_df(
        f"""
        SELECT purchase_order_id, supplier_id, location_id, order_date, promised_date,
               order_amount_eur, status, currency_code
        FROM silver.purchase_orders
        {where}
        ORDER BY order_date DESC
        LIMIT ? OFFSET ?
        """,
        params,
    )


def price_variance() -> pd.DataFrame:
    return query_df(
        """
        SELECT fp.material_id, m.material_name,
               AVG(fp.unit_price) AS avg_po_price,
               AVG(m.standard_cost_eur) AS standard_cost,
               AVG(fp.unit_price) - AVG(m.standard_cost_eur) AS price_variance
        FROM gold.fact_procurement fp
        JOIN gold.dim_material m ON fp.material_id = m.material_id
        GROUP BY 1, 2
        ORDER BY ABS(AVG(fp.unit_price) - AVG(m.standard_cost_eur)) DESC
        LIMIT 25
        """
    )


def open_order_value() -> float:
    df = query_df("SELECT COALESCE(SUM(order_amount_eur),0) AS v FROM silver.purchase_orders WHERE status = 'Open'")
    return float(df.iloc[0]["v"])


def pareto_spend() -> pd.DataFrame:
    df = spend_by_supplier(limit=1000)
    df["cum_spend"] = df["spend_eur"].cumsum()
    total = df["spend_eur"].sum() or 1
    df["cum_share"] = df["cum_spend"] / total
    return df
