"""Governed business data products and machine-readable contracts."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd
import yaml

from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection, query_df
from enterpriseiq.quality.engine import compute_quality_score

PRODUCTS = [
    {
        "product_id": "DP-PROC-SPEND",
        "business_name": "Procurement Spend Data Product",
        "description": "Governed procurement spend by supplier, category, location, and contract coverage.",
        "business_owner": "Head of Procurement",
        "technical_owner": "Enterprise Data Engineering",
        "classification": "Internal",
        "source_lineage": "silver.purchase_orders -> gold.fact_procurement -> DP-PROC-SPEND",
        "version": "1.0.0",
        "limitations": "Spend is based on purchase order item values, not cash disbursements.",
        "associated_kpis": "procurement_spend,open_purchase_orders",
        "schema": {"grain": "purchase order item", "table": "gold.fact_procurement"},
    },
    {
        "product_id": "DP-SUP-PERF",
        "business_name": "Supplier Performance Data Product",
        "description": "Supplier scorecards covering delivery, quality, spend, and risk indicators.",
        "business_owner": "Supplier Manager",
        "technical_owner": "Enterprise Data Engineering",
        "classification": "Internal",
        "source_lineage": "silver.suppliers + goods receipts + quality incidents -> gold.fact_supplier_performance",
        "version": "1.0.0",
        "limitations": "Risk scores are analytical indicators, not confirmed supplier misconduct.",
        "associated_kpis": "supplier_otd",
        "schema": {"grain": "supplier", "table": "gold.fact_supplier_performance"},
    },
    {
        "product_id": "DP-FIN-PERF",
        "business_name": "Financial Performance Data Product",
        "description": "Revenue, cost, margin, budget variance, and working-capital indicators.",
        "business_owner": "Head of Controlling",
        "technical_owner": "Finance Analytics",
        "classification": "Confidential",
        "source_lineage": "silver.general_ledger_entries + budgets + sales -> gold.fact_finance",
        "version": "1.0.0",
        "limitations": "Educational analytical ledger; not a legally compliant accounting close.",
        "associated_kpis": "total_revenue,gross_profit,gross_margin",
        "schema": {"grain": "GL entry / month", "table": "gold.fact_finance"},
    },
    {
        "product_id": "DP-INV-INT",
        "business_name": "Inventory Intelligence Data Product",
        "description": "Current stock, valuation, aging, stockout, and overstock indicators.",
        "business_owner": "Head of Supply Planning",
        "technical_owner": "Enterprise Data Engineering",
        "classification": "Internal",
        "source_lineage": "silver.inventory_movements -> gold.inventory_current",
        "version": "1.0.0",
        "limitations": "Current balances are movement-derived and are not the sum of historical snapshots.",
        "associated_kpis": "inventory_value",
        "schema": {"grain": "material-warehouse current balance", "table": "gold.inventory_current"},
    },
    {
        "product_id": "DP-SALES-PERF",
        "business_name": "Sales Performance Data Product",
        "description": "Revenue, fulfillment, customer, and product performance.",
        "business_owner": "Head of Sales",
        "technical_owner": "Commercial Analytics",
        "classification": "Internal",
        "source_lineage": "silver.sales_orders -> gold.fact_sales",
        "version": "1.0.0",
        "limitations": "Cancelled orders are excluded from revenue.",
        "associated_kpis": "total_revenue,gross_margin",
        "schema": {"grain": "sales order item", "table": "gold.fact_sales"},
    },
    {
        "product_id": "DP-PROC-EFF",
        "business_name": "Business Process Efficiency Data Product",
        "description": "P2P and O2C throughput, variants, bottlenecks, and SLA performance.",
        "business_owner": "Process Excellence Lead",
        "technical_owner": "Process Mining Engineering",
        "classification": "Internal",
        "source_lineage": "silver.process_events -> gold.fact_process_performance",
        "version": "1.0.0",
        "limitations": "Event timestamps missing from source are quarantined before mining.",
        "associated_kpis": "supplier_otd",
        "schema": {"grain": "process case", "table": "gold.fact_process_performance"},
    },
]


def build_data_products() -> pd.DataFrame:
    settings = get_settings()
    quality = query_df("SELECT * FROM quality.results")
    score = compute_quality_score(quality) if not quality.empty else 0.0
    refresh = datetime.now(timezone.utc).replace(tzinfo=None)
    rows = []
    contracts_dir = settings.resolve(settings.contracts_dir)
    contracts_dir.mkdir(parents=True, exist_ok=True)
    for product in PRODUCTS:
        row = {
            **{k: v for k, v in product.items() if k != "schema"},
            "refresh_timestamp": refresh,
            "quality_score": score,
            "schema_json": json.dumps(product["schema"]),
        }
        rows.append(row)
        contract = {
            "apiVersion": "enterpriseiq/v1",
            "kind": "DataContract",
            "metadata": {"id": product["product_id"], "name": product["business_name"], "version": product["version"]},
            "owner": {"business": product["business_owner"], "technical": product["technical_owner"]},
            "classification": product["classification"],
            "schema": product["schema"],
            "quality": {"score": score, "refresh_timestamp": str(refresh)},
            "lineage": product["source_lineage"],
            "limitations": product["limitations"],
            "kpis": product["associated_kpis"].split(","),
        }
        (contracts_dir / f"{product['product_id']}.yaml").write_text(yaml.safe_dump(contract, sort_keys=False), encoding="utf-8")
        (contracts_dir / f"{product['product_id']}.json").write_text(json.dumps(contract, indent=2, default=str), encoding="utf-8")

    df = pd.DataFrame(rows)
    lineage = pd.DataFrame(
        [
            {"source_object": "raw ERP extracts", "target_object": "bronze.*", "transformation": "ingest_raw_to_bronze", "layer": "bronze"},
            {"source_object": "bronze.*", "target_object": "silver.*", "transformation": "build_silver_layer", "layer": "silver"},
            {"source_object": "silver.*", "target_object": "gold.fact_*", "transformation": "build_gold_layer", "layer": "gold"},
            {"source_object": "gold.fact_procurement", "target_object": "DP-PROC-SPEND", "transformation": "data product publication", "layer": "product"},
            {"source_object": "gold.fact_supplier_performance", "target_object": "DP-SUP-PERF", "transformation": "data product publication", "layer": "product"},
            {"source_object": "gold.fact_finance", "target_object": "DP-FIN-PERF", "transformation": "data product publication", "layer": "product"},
            {"source_object": "gold.inventory_current", "target_object": "DP-INV-INT", "transformation": "data product publication", "layer": "product"},
            {"source_object": "gold.fact_sales", "target_object": "DP-SALES-PERF", "transformation": "data product publication", "layer": "product"},
            {"source_object": "gold.fact_process_performance", "target_object": "DP-PROC-EFF", "transformation": "data product publication", "layer": "product"},
            {"source_object": "DP-*", "target_object": "KPI registry", "transformation": "semantic KPI calculation", "layer": "semantic"},
        ]
    )
    with get_connection(read_only=False) as conn:
        conn.execute("DELETE FROM governance.data_products")
        conn.register("dp_df", df)
        conn.execute(
            """
            INSERT INTO governance.data_products
            SELECT product_id, business_name, description, business_owner, technical_owner,
                   classification, refresh_timestamp, quality_score, source_lineage, version,
                   limitations, associated_kpis, schema_json
            FROM dp_df
            """
        )
        conn.unregister("dp_df")
        conn.execute("DELETE FROM governance.lineage")
        conn.register("lin_df", lineage)
        conn.execute("INSERT INTO governance.lineage SELECT * FROM lin_df")
        conn.unregister("lin_df")
    return df


def list_data_products(search: str | None = None) -> pd.DataFrame:
    df = query_df("SELECT * FROM governance.data_products ORDER BY product_id")
    if search:
        mask = df.apply(lambda r: search.lower() in str(r.values).lower(), axis=1)
        df = df[mask]
    return df
