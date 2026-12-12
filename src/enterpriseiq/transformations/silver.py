"""Silver layer: cleaning, standardization, validation, and quarantine."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection
from enterpriseiq.ingestion.bronze import SOURCE_TABLES

logger = get_logger(__name__)

VALID_CURRENCIES = {"EUR", "USD", "GBP"}
DATE_COLUMNS = {
    "purchase_orders": ["order_date", "promised_date"],
    "goods_receipts": ["receipt_date"],
    "supplier_invoices": ["invoice_date", "due_date"],
    "supplier_payments": ["payment_date"],
    "sales_orders": ["order_date", "promised_date"],
    "shipments": ["ship_date"],
    "customer_invoices": ["invoice_date", "due_date"],
    "customer_payments": ["payment_date"],
    "inventory_movements": ["movement_date"],
    "inventory_snapshots": ["snapshot_date"],
    "general_ledger_entries": ["posting_date"],
    "quality_incidents": ["incident_date"],
    "currency_rates": ["rate_date"],
    "calendar": ["calendar_date"],
    "supplier_contracts": ["contract_start", "contract_end"],
}
TIMESTAMP_COLUMNS = {
    "purchase_requisitions": ["created_at", "approved_at"],
    "goods_receipts": ["posted_at"],
    "supplier_invoices": ["received_at"],
    "process_events": ["timestamp"],
    "suppliers": ["created_at"],
}
PRIMARY_KEYS = {
    "companies": "company_id",
    "business_locations": "location_id",
    "departments": "department_id",
    "cost_centers": "cost_center_id",
    "suppliers": "supplier_id",
    "supplier_contracts": "contract_id",
    "customers": "customer_id",
    "materials": "material_id",
    "material_categories": "category_id",
    "warehouses": "warehouse_id",
    "employees": "employee_id",
    "purchase_requisitions": "requisition_id",
    "purchase_orders": "purchase_order_id",
    "purchase_order_items": "po_item_id",
    "goods_receipts": "goods_receipt_id",
    "supplier_invoices": "invoice_id",
    "supplier_invoice_items": "invoice_item_id",
    "supplier_payments": "payment_id",
    "sales_orders": "sales_order_id",
    "sales_order_items": "so_item_id",
    "shipments": "shipment_id",
    "customer_invoices": "customer_invoice_id",
    "customer_payments": "customer_payment_id",
    "inventory_movements": "movement_id",
    "general_ledger_entries": "gl_entry_id",
    "budgets": "budget_id",
    "quality_incidents": "incident_id",
    "process_events": "event_id",
}


def _quarantine(conn, dataset: str, record_key: str, reason: str, payload: str) -> None:
    conn.execute(
        """
        INSERT INTO quality.quarantine
        VALUES (?, ?, ?, ?, ?)
        """,
        [dataset, record_key, reason, payload, datetime.now(timezone.utc).replace(tzinfo=None)],
    )


def build_silver_layer(profile_name: str) -> dict[str, int]:
    settings = get_settings()
    silver_dir = settings.resolve(settings.silver_dir) / profile_name
    quarantine_dir = settings.resolve(settings.quarantine_dir) / profile_name
    silver_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}

    with get_connection(read_only=False) as conn:
        conn.execute("DELETE FROM quality.quarantine")
        suppliers = conn.execute("SELECT supplier_id FROM bronze.suppliers").df()
        materials = conn.execute("SELECT material_id FROM bronze.materials").df()
        customers = conn.execute("SELECT customer_id FROM bronze.customers").df()
        supplier_ids = set(suppliers["supplier_id"].astype(str))
        material_ids = set(materials["material_id"].astype(str))
        customer_ids = set(customers["customer_id"].astype(str))

        for table in SOURCE_TABLES:
            df = conn.execute(f"SELECT * FROM bronze.{table}").df()
            if df.empty:
                conn.execute(f"CREATE OR REPLACE TABLE silver.{table} AS SELECT * FROM bronze.{table} WHERE 1=0")
                counts[table] = 0
                continue

            for col in DATE_COLUMNS.get(table, []):
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce").dt.date
            for col in TIMESTAMP_COLUMNS.get(table, []):
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce")

            if "currency_code" in df.columns:
                df["currency_code"] = df["currency_code"].astype(str).str.upper().str.strip()

            pk = PRIMARY_KEYS.get(table)
            rejected_idx = []
            if pk and pk in df.columns:
                dup_mask = df[pk].duplicated(keep="first")
                for idx in df.index[dup_mask]:
                    rejected_idx.append(idx)
                    _quarantine(conn, table, str(df.at[idx, pk]), "duplicate_primary_key", df.loc[idx].to_json())
                df = df.loc[~dup_mask].copy()

            if "currency_code" in df.columns:
                invalid_ccy = ~df["currency_code"].isin(VALID_CURRENCIES)
                for idx in df.index[invalid_ccy]:
                    key = str(df.at[idx, pk]) if pk else str(idx)
                    _quarantine(conn, table, key, "invalid_currency_code", df.loc[idx].to_json())
                    rejected_idx.append(idx)
                df = df.loc[~invalid_ccy].copy()

            if table == "supplier_invoices":
                missing_supplier = ~df["supplier_id"].astype(str).isin(supplier_ids)
                for idx in df.index[missing_supplier]:
                    _quarantine(conn, table, str(df.at[idx, "invoice_id"]), "missing_supplier_reference", df.loc[idx].to_json())
                df = df.loc[~missing_supplier].copy()

            if table in {"purchase_order_items", "supplier_invoice_items", "sales_order_items", "inventory_movements"}:
                if "material_id" in df.columns:
                    missing_mat = ~df["material_id"].astype(str).isin(material_ids)
                    for idx in df.index[missing_mat]:
                        key_col = PRIMARY_KEYS.get(table, "material_id")
                        _quarantine(conn, table, str(df.at[idx, key_col]), "missing_material_reference", df.loc[idx].to_json())
                    df = df.loc[~missing_mat].copy()

            if table == "sales_orders":
                missing_cus = ~df["customer_id"].astype(str).isin(customer_ids)
                for idx in df.index[missing_cus]:
                    _quarantine(conn, table, str(df.at[idx, "sales_order_id"]), "missing_customer_reference", df.loc[idx].to_json())
                df = df.loc[~missing_cus].copy()

            if table == "process_events":
                missing_ts = df["timestamp"].isna()
                for idx in df.index[missing_ts]:
                    _quarantine(conn, table, str(df.at[idx, "event_id"]), "missing_event_timestamp", df.loc[idx].to_json())
                df = df.loc[~missing_ts].copy()

            if table == "inventory_movements":
                df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")

            if table == "general_ledger_entries":
                df["debit_amount"] = pd.to_numeric(df["debit_amount"], errors="coerce").fillna(0)
                df["credit_amount"] = pd.to_numeric(df["credit_amount"], errors="coerce").fillna(0)
                df["posting_date"] = pd.to_datetime(df["posting_date"], errors="coerce")
                invalid_dates = df["posting_date"].isna()
                for idx in df.index[invalid_dates]:
                    _quarantine(conn, table, str(df.at[idx, "gl_entry_id"]), "invalid_posting_date", df.loc[idx].to_json())
                df = df.loc[~invalid_dates].copy()
                df["posting_date"] = df["posting_date"].dt.date

            silver_path = silver_dir / f"{table}.parquet"
            df.to_parquet(silver_path, index=False)
            conn.register("silver_df", df)
            conn.execute(f"CREATE OR REPLACE TABLE silver.{table} AS SELECT * FROM silver_df")
            conn.unregister("silver_df")
            counts[table] = int(len(df))
            logger.info("Built silver.%s rows=%s", table, len(df))

        quarantine_df = conn.execute("SELECT * FROM quality.quarantine").df()
        if not quarantine_df.empty:
            quarantine_df.to_parquet(quarantine_dir / "quarantine.parquet", index=False)
            quarantine_df.to_csv(quarantine_dir / "quarantine.csv", index=False)
        logger.info("Quarantined records: %s", len(quarantine_df))
    return counts
