"""Idempotent bronze ingestion from raw CSV/Parquet into immutable Parquet."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection
from enterpriseiq.database.schema import apply_schema

logger = get_logger(__name__)

SOURCE_TABLES = [
    "companies",
    "business_locations",
    "departments",
    "cost_centers",
    "suppliers",
    "supplier_contracts",
    "customers",
    "materials",
    "material_categories",
    "warehouses",
    "employees",
    "currency_rates",
    "calendar",
    "purchase_requisitions",
    "purchase_orders",
    "purchase_order_items",
    "goods_receipts",
    "supplier_invoices",
    "supplier_invoice_items",
    "supplier_payments",
    "sales_orders",
    "sales_order_items",
    "shipments",
    "customer_invoices",
    "customer_payments",
    "inventory_movements",
    "inventory_snapshots",
    "general_ledger_entries",
    "budgets",
    "quality_incidents",
    "process_events",
]


def _usable_file(path: Path) -> Path | None:
    if path.exists() and path.stat().st_size > 0:
        return path
    return None


def _checksum(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ingest_raw_to_bronze(profile_name: str, batch_id: str | None = None) -> dict[str, Any]:
    settings = get_settings()
    apply_schema()
    raw_dir = settings.resolve(settings.raw_dir) / profile_name
    bronze_dir = settings.resolve(settings.bronze_dir) / profile_name
    bronze_dir.mkdir(parents=True, exist_ok=True)
    batch_id = batch_id or datetime.now(timezone.utc).strftime("BATCH-%Y%m%d%H%M%S")
    ingested_at = datetime.now(timezone.utc).replace(tzinfo=None)
    results = []

    with get_connection(read_only=False) as conn:
        for table in SOURCE_TABLES:
            parquet_src = raw_dir / f"{table}.parquet"
            csv_src = raw_dir / f"{table}.csv"
            source_path = _usable_file(parquet_src) or _usable_file(csv_src)
            if source_path is None:
                logger.warning("Missing raw source for %s", table)
                continue
            checksum = _checksum(source_path)
            bronze_path = bronze_dir / f"{table}.parquet"
            existing = conn.execute(
                """
                SELECT checksum FROM meta.ingestion_log
                WHERE source_name = ? AND checksum = ? AND status = 'SUCCESS'
                ORDER BY ingested_at DESC LIMIT 1
                """,
                [table, checksum],
            ).fetchone()
            if existing and _usable_file(bronze_path) is not None:
                logger.info("Skipping unchanged source %s", table)
                try:
                    df = pd.read_parquet(bronze_path)
                except Exception:
                    logger.warning("Unreadable bronze file for %s. Reloading the raw source.", table)
                else:
                    results.append({"table": table, "rows": len(df), "status": "SKIPPED", "checksum": checksum})
                    continue

            df = pd.read_parquet(source_path) if source_path.suffix == ".parquet" else pd.read_csv(source_path)
            df["_source_name"] = table
            df["_source_file"] = source_path.name
            df["_ingested_at"] = ingested_at
            df["_batch_id"] = batch_id
            df["_checksum"] = checksum
            df.to_parquet(bronze_path, index=False)
            conn.register("bronze_df", df)
            conn.execute(f"CREATE OR REPLACE TABLE bronze.{table} AS SELECT * FROM bronze_df")
            conn.unregister("bronze_df")
            conn.execute(
                """
                INSERT INTO meta.ingestion_log
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    batch_id,
                    table,
                    str(source_path),
                    str(bronze_path),
                    int(len(df)),
                    checksum,
                    ingested_at,
                    "SUCCESS",
                ],
            )
            results.append({"table": table, "rows": len(df), "status": "SUCCESS", "checksum": checksum})
            logger.info("Ingested bronze.%s rows=%s", table, len(df))

    summary = {"batch_id": batch_id, "profile": profile_name, "tables": results}
    (bronze_dir / "ingestion_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
