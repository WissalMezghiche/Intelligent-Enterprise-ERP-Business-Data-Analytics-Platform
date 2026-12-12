"""Sales analytics queries."""

from __future__ import annotations

import pandas as pd

from enterpriseiq.database.connection import query_df


def sales_summary() -> dict:
    df = query_df(
        """
        SELECT
            COALESCE(SUM(line_amount_eur),0) AS revenue,
            COUNT(DISTINCT sales_order_id) AS orders,
            AVG(line_amount_eur) AS avg_line_value,
            AVG(fulfillment_rate) AS fulfillment_rate
        FROM gold.fact_sales
        """
    )
    rec = df.iloc[0].to_dict()
    rec["average_order_value"] = float(
        query_df("SELECT AVG(order_amount_eur) AS aov FROM silver.sales_orders WHERE status <> 'Cancelled'").iloc[0]["aov"]
        or 0
    )
    return rec


def revenue_by_customer(limit: int = 20) -> pd.DataFrame:
    return query_df(
        """
        SELECT fs.customer_id, c.customer_name, c.segment, SUM(fs.line_amount_eur) AS revenue, SUM(fs.gross_profit_eur) AS gross_profit
        FROM gold.fact_sales fs
        JOIN gold.dim_customer c ON fs.customer_id = c.customer_id
        GROUP BY 1, 2, 3
        ORDER BY revenue DESC
        LIMIT ?
        """,
        [limit],
    )


def revenue_by_product(limit: int = 20) -> pd.DataFrame:
    return query_df(
        """
        SELECT fs.material_id, m.material_name, SUM(fs.line_amount_eur) AS revenue
        FROM gold.fact_sales fs
        JOIN gold.dim_material m ON fs.material_id = m.material_id
        GROUP BY 1, 2
        ORDER BY revenue DESC
        LIMIT ?
        """,
        [limit],
    )


def revenue_by_region() -> pd.DataFrame:
    return query_df(
        """
        SELECT l.region, l.location_name, SUM(fs.line_amount_eur) AS revenue
        FROM gold.fact_sales fs
        JOIN gold.dim_location l ON fs.location_id = l.location_id
        GROUP BY 1, 2
        ORDER BY revenue DESC
        """
    )


def late_payments() -> pd.DataFrame:
    return query_df(
        """
        SELECT customer_id, COUNT(*) AS late_payments, AVG(days_late) AS avg_days_late, SUM(amount_eur) AS amount_eur
        FROM silver.customer_payments
        WHERE days_late > 0
        GROUP BY 1
        ORDER BY late_payments DESC
        """
    )


def monthly_sales() -> pd.DataFrame:
    return query_df(
        """
        SELECT DATE_TRUNC('month', order_date) AS month, SUM(line_amount_eur) AS revenue
        FROM gold.fact_sales
        GROUP BY 1
        ORDER BY 1
        """
    )
