"""Inventory intelligence. Current balances come from movements, not snapshot sums."""

from __future__ import annotations

import pandas as pd

from enterpriseiq.database.connection import query_df


def inventory_summary() -> dict:
    current = query_df(
        """
        SELECT
            COALESCE(SUM(inventory_value_eur),0) AS inventory_value,
            COALESCE(SUM(on_hand_qty),0) AS on_hand_qty,
            COUNT(*) AS sku_locations
        FROM gold.inventory_current
        """
    )
    cogs = query_df("SELECT COALESCE(SUM(cogs_eur),0) AS cogs FROM gold.fact_sales")
    value = float(current.iloc[0]["inventory_value"])
    turnover = (float(cogs.iloc[0]["cogs"]) / value) if value else 0
    dio = (365 / turnover) if turnover else None
    return {
        "inventory_value": value,
        "on_hand_qty": float(current.iloc[0]["on_hand_qty"]),
        "sku_locations": int(current.iloc[0]["sku_locations"]),
        "inventory_turnover": turnover,
        "days_inventory_outstanding": dio,
    }


def current_stock() -> pd.DataFrame:
    return query_df(
        """
        SELECT ic.*, m.material_name, m.reorder_point, m.safety_stock, m.abc_class, w.warehouse_name, w.location_id
        FROM gold.inventory_current ic
        JOIN gold.dim_material m ON ic.material_id = m.material_id
        JOIN gold.dim_warehouse w ON ic.warehouse_id = w.warehouse_id
        """
    )


def stockout_and_overstock() -> pd.DataFrame:
    df = current_stock()
    df["stockout_flag"] = df["on_hand_qty"] <= df["safety_stock"]
    df["overstock_flag"] = df["on_hand_qty"] >= (df["reorder_point"] * 3)
    df["reorder_recommendation"] = df.apply(
        lambda r: max(int(r["reorder_point"] - r["on_hand_qty"]), 0) if r["on_hand_qty"] <= r["reorder_point"] else 0,
        axis=1,
    )
    return df


def abc_analysis() -> pd.DataFrame:
    df = query_df(
        """
        SELECT material_id, SUM(ABS(movement_value_eur)) AS movement_value
        FROM gold.fact_inventory_movements
        GROUP BY 1
        ORDER BY movement_value DESC
        """
    )
    total = df["movement_value"].sum() or 1
    df["cum_share"] = df["movement_value"].cumsum() / total
    df["abc_class"] = df["cum_share"].apply(lambda x: "A" if x <= 0.8 else "B" if x <= 0.95 else "C")
    return df


def aging() -> pd.DataFrame:
    return query_df(
        """
        SELECT
            material_id,
            warehouse_id,
            on_hand_qty,
            last_movement_date,
            DATE_DIFF('day', last_movement_date, (SELECT MAX(movement_date) FROM silver.inventory_movements)) AS days_since_movement
        FROM gold.inventory_current
        ORDER BY days_since_movement DESC
        """
    )


def warehouse_utilization() -> pd.DataFrame:
    return query_df(
        """
        SELECT w.warehouse_id, w.warehouse_name, w.capacity_units,
               COALESCE(SUM(ic.on_hand_qty),0) AS on_hand_qty,
               COALESCE(SUM(ic.on_hand_qty),0) / NULLIF(w.capacity_units, 0) AS utilization
        FROM gold.dim_warehouse w
        LEFT JOIN gold.inventory_current ic ON w.warehouse_id = ic.warehouse_id
        GROUP BY 1, 2, 3
        """
    )
