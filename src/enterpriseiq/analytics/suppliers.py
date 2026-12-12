"""Supplier intelligence queries."""

from __future__ import annotations

import pandas as pd

from enterpriseiq.database.connection import query_df


def supplier_scorecards() -> pd.DataFrame:
    return query_df(
        """
        SELECT
            sp.supplier_id,
            s.supplier_name,
            s.country_code,
            s.risk_tier,
            sp.spend_eur,
            sp.on_time_delivery_rate,
            sp.fill_rate,
            sp.avg_lead_time_days,
            sp.quality_incident_count,
            CASE WHEN sp.spend_eur = 0 THEN 0 ELSE sp.defect_qty / NULLIF(sp.purchase_order_count, 0) END AS defect_rate,
            (0.40 * COALESCE(sp.on_time_delivery_rate,0)
             + 0.25 * COALESCE(sp.fill_rate,0)
             + 0.20 * COALESCE(s.reliability_score,0)
             + 0.15 * (1 - LEAST(COALESCE(sp.quality_incident_count,0) / 10.0, 1))) AS score
        FROM gold.fact_supplier_performance sp
        JOIN gold.dim_supplier s ON sp.supplier_id = s.supplier_id
        ORDER BY score DESC
        """
    )


def supplier_detail(supplier_id: str) -> dict:
    master = query_df("SELECT * FROM gold.dim_supplier WHERE supplier_id = ?", [supplier_id])
    perf = query_df("SELECT * FROM gold.fact_supplier_performance WHERE supplier_id = ?", [supplier_id])
    contracts = query_df("SELECT * FROM silver.supplier_contracts WHERE supplier_id = ?", [supplier_id])
    incidents = query_df("SELECT * FROM silver.quality_incidents WHERE supplier_id = ?", [supplier_id])
    return {
        "master": master.to_dict("records"),
        "performance": perf.to_dict("records"),
        "contracts": contracts.to_dict("records"),
        "incidents": incidents.to_dict("records"),
    }


def concentration() -> pd.DataFrame:
    df = query_df(
        """
        SELECT supplier_id, spend_eur
        FROM gold.fact_supplier_performance
        ORDER BY spend_eur DESC
        """
    )
    total = df["spend_eur"].sum() or 1
    df["share"] = df["spend_eur"] / total
    df["cum_share"] = df["share"].cumsum()
    return df


def contract_expiry(days: int = 90) -> pd.DataFrame:
    return query_df(
        """
        SELECT c.*, s.supplier_name
        FROM silver.supplier_contracts c
        JOIN silver.suppliers s ON c.supplier_id = s.supplier_id
        WHERE c.contract_end <= CURRENT_DATE + (? * INTERVAL 1 DAY)
        ORDER BY c.contract_end
        """,
        [days],
    )


def risk_explanation(supplier_id: str) -> dict:
    scorecards = supplier_scorecards()
    row = scorecards[scorecards["supplier_id"] == supplier_id]
    if row.empty:
        return {"supplier_id": supplier_id, "found": False}
    rec = row.iloc[0].to_dict()
    factors = []
    if rec["on_time_delivery_rate"] < 0.85:
        factors.append("On-time delivery is below 85%.")
    if rec["fill_rate"] < 0.90:
        factors.append("Order fill rate is below 90%.")
    if rec["quality_incident_count"] > 0:
        factors.append(f"{int(rec['quality_incident_count'])} quality incidents are recorded.")
    if rec["avg_lead_time_days"] and rec["avg_lead_time_days"] > 20:
        factors.append("Average lead time exceeds 20 days.")
    if not factors:
        factors.append("No major delivery or quality risk factors exceeded the review thresholds.")
    rec["risk_factors"] = factors
    rec["disclaimer"] = "Risk indicators support review and are not confirmed misconduct findings."
    return rec
