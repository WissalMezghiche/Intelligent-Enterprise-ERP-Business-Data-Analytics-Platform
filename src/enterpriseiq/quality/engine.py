"""Data quality framework covering completeness, uniqueness, validity, consistency, RI, and timeliness."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection

logger = get_logger(__name__)


def _result(
    rule_id: str,
    description: str,
    dataset: str,
    dimension: str,
    evaluated: int,
    failed: int,
    severity: str,
    remediation: str,
) -> dict[str, Any]:
    return {
        "rule_id": rule_id,
        "rule_description": description,
        "dataset": dataset,
        "dimension": dimension,
        "executed_at": datetime.now(timezone.utc).replace(tzinfo=None),
        "records_evaluated": int(evaluated),
        "failed_records": int(failed),
        "severity": severity,
        "status": "PASS" if failed == 0 else "FAIL",
        "remediation": remediation,
    }


def run_quality_checks() -> pd.DataFrame:
    settings = get_settings()
    rows: list[dict[str, Any]] = []
    with get_connection(read_only=False) as conn:
        def count(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        suppliers = count("SELECT COUNT(*) FROM silver.suppliers")
        dup_suppliers = count(
            "SELECT COUNT(*) FROM (SELECT supplier_id FROM silver.suppliers GROUP BY supplier_id HAVING COUNT(*) > 1)"
        )
        rows.append(_result("DQ-UNQ-001", "Unique supplier identifiers", "silver.suppliers", "uniqueness", suppliers, dup_suppliers, "High", "Deduplicate supplier master records."))

        po_count = count("SELECT COUNT(*) FROM silver.purchase_orders")
        dup_po = count(
            "SELECT COUNT(*) FROM (SELECT purchase_order_id FROM silver.purchase_orders GROUP BY purchase_order_id HAVING COUNT(*) > 1)"
        )
        rows.append(_result("DQ-UNQ-002", "Unique purchase order identifiers", "silver.purchase_orders", "uniqueness", po_count, dup_po, "High", "Investigate duplicate purchase order keys."))

        invalid_ccy = count("SELECT COUNT(*) FROM silver.purchase_orders WHERE currency_code NOT IN ('EUR','USD','GBP')")
        rows.append(_result("DQ-VAL-001", "Valid currency codes on purchase orders", "silver.purchase_orders", "validity", po_count, invalid_ccy, "High", "Correct or quarantine invalid currency codes."))

        neg_qty = count("SELECT COUNT(*) FROM silver.purchase_order_items WHERE quantity_ordered < 0")
        poi_count = count("SELECT COUNT(*) FROM silver.purchase_order_items")
        rows.append(_result("DQ-VAL-002", "Nonnegative ordered quantities", "silver.purchase_order_items", "validity", poi_count, neg_qty, "High", "Correct negative quantities before analytics."))

        gl_count = count("SELECT COUNT(*) FROM silver.general_ledger_entries")
        invalid_posting = count("SELECT COUNT(*) FROM silver.general_ledger_entries WHERE posting_date IS NULL")
        rows.append(_result("DQ-VAL-003", "Valid financial posting dates", "silver.general_ledger_entries", "validity", gl_count, invalid_posting, "High", "Repair missing posting dates."))

        missing_mat = count(
            """
            SELECT COUNT(*) FROM silver.purchase_order_items poi
            LEFT JOIN silver.materials m ON poi.material_id = m.material_id
            WHERE m.material_id IS NULL
            """
        )
        rows.append(_result("DQ-RI-001", "Existing material references on PO items", "silver.purchase_order_items", "referential_integrity", poi_count, missing_mat, "High", "Restore missing material master records."))

        missing_sup = count(
            """
            SELECT COUNT(*) FROM silver.purchase_orders po
            LEFT JOIN silver.suppliers s ON po.supplier_id = s.supplier_id
            WHERE s.supplier_id IS NULL
            """
        )
        rows.append(_result("DQ-RI-002", "Existing supplier references on purchase orders", "silver.purchase_orders", "referential_integrity", po_count, missing_sup, "High", "Restore missing supplier master records."))

        invoice_mismatch = count(
            """
            SELECT COUNT(*) FROM (
                SELECT i.invoice_id, i.net_amount, SUM(ii.line_amount) AS item_total
                FROM silver.supplier_invoices i
                JOIN silver.supplier_invoice_items ii ON i.invoice_id = ii.invoice_id
                GROUP BY i.invoice_id, i.net_amount
                HAVING ABS(i.net_amount - SUM(ii.line_amount)) > 0.05
            )
            """
        )
        inv_count = count("SELECT COUNT(*) FROM silver.supplier_invoices")
        rows.append(_result("DQ-CON-001", "Invoice header totals equal item totals", "silver.supplier_invoices", "consistency", inv_count, invoice_mismatch, "High", "Reconcile invoice headers with line items."))

        missing_ts = count("SELECT COUNT(*) FROM quality.quarantine WHERE rejection_reason = 'missing_event_timestamp'")
        event_count = count("SELECT COUNT(*) FROM bronze.process_events")
        rows.append(_result("DQ-COM-001", "Process events have timestamps", "bronze.process_events", "completeness", event_count, missing_ts, "Medium", "Repair missing event timestamps before process mining."))

        unbalanced = count(
            """
            SELECT COUNT(*) FROM (
                SELECT document_id, SUM(debit_amount) AS d, SUM(credit_amount) AS c
                FROM silver.general_ledger_entries
                GROUP BY document_id
                HAVING ABS(SUM(debit_amount) - SUM(credit_amount)) > 0.05
            )
            """
        )
        docs = count("SELECT COUNT(DISTINCT document_id) FROM silver.general_ledger_entries")
        rows.append(_result("DQ-CON-002", "Balanced financial journal entries", "silver.general_ledger_entries", "consistency", docs, unbalanced, "High", "Investigate unbalanced journal documents."))

        stale = count(
            """
            SELECT COUNT(*) FROM silver.purchase_orders
            WHERE order_date < (SELECT MIN(calendar_date) FROM silver.calendar)
            """
        )
        rows.append(_result("DQ-TIM-001", "Purchase orders fall within the business calendar", "silver.purchase_orders", "timeliness", po_count, stale, "Low", "Review orders outside the analytical calendar."))

        invalid_status = count(
            """
            SELECT COUNT(*) FROM silver.sales_orders
            WHERE status NOT IN ('Open','Closed','Cancelled','Returned')
            """
        )
        so_count = count("SELECT COUNT(*) FROM silver.sales_orders")
        rows.append(_result("DQ-VAL-004", "Valid sales order status values", "silver.sales_orders", "validity", so_count, invalid_status, "Medium", "Standardize sales order statuses."))

        null_supplier_name = count("SELECT COUNT(*) FROM silver.suppliers WHERE supplier_name IS NULL OR supplier_name = ''")
        rows.append(_result("DQ-COM-002", "Supplier names are populated", "silver.suppliers", "completeness", suppliers, null_supplier_name, "Medium", "Complete supplier master names."))

        results = pd.DataFrame(rows)
        conn.execute("DELETE FROM quality.results")
        conn.register("quality_df", results)
        conn.execute("INSERT INTO quality.results SELECT * FROM quality_df")
        conn.unregister("quality_df")

        score = compute_quality_score(results)
        logger.info("Data quality score=%.4f rules=%s", score, len(results))
        settings.resolve(settings.reports_dir).mkdir(parents=True, exist_ok=True)
        results.to_csv(settings.resolve(settings.reports_dir) / "data_quality_results.csv", index=False)
        return results


def compute_quality_score(results: pd.DataFrame) -> float:
    settings = get_settings()
    weights = {
        "completeness": settings.completeness_weight,
        "uniqueness": settings.uniqueness_weight,
        "validity": settings.validity_weight,
        "consistency": settings.consistency_weight,
        "referential_integrity": settings.referential_weight,
        "timeliness": settings.timeliness_weight,
    }
    if results.empty:
        return 0.0
    dimension_scores = []
    for dimension, weight in weights.items():
        subset = results[results["dimension"] == dimension]
        if subset.empty:
            dimension_scores.append(weight * 1.0)
            continue
        evaluated = subset["records_evaluated"].sum()
        failed = subset["failed_records"].sum()
        pass_rate = 1.0 if evaluated == 0 else max(0.0, 1.0 - (failed / evaluated))
        dimension_scores.append(weight * pass_rate)
    return round(float(sum(dimension_scores)), 4)
