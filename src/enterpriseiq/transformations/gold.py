"""Gold star schemas and analytical fact tables."""

from __future__ import annotations

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection

logger = get_logger(__name__)

GOLD_SQL = """
CREATE OR REPLACE TABLE gold.dim_date AS
SELECT
    calendar_date AS date_key,
    year,
    month,
    quarter,
    week,
    day_of_week,
    is_weekend,
    is_business_day,
    fiscal_year,
    fiscal_period,
    seasonal_weight
FROM silver.calendar;

CREATE OR REPLACE TABLE gold.dim_company AS
SELECT company_id, company_name, legal_form, country_code, currency_code, headquarters_location_id
FROM silver.companies;

CREATE OR REPLACE TABLE gold.dim_location AS
SELECT location_id, location_name, city, country_code, region, business_unit, timezone, company_id
FROM silver.business_locations;

CREATE OR REPLACE TABLE gold.dim_cost_center AS
SELECT cost_center_id, cost_center_name, department_id, location_id, company_id, manager_employee_id
FROM silver.cost_centers;

CREATE OR REPLACE TABLE gold.dim_currency AS
SELECT DISTINCT from_currency AS currency_code
FROM silver.currency_rates;

CREATE OR REPLACE TABLE gold.dim_supplier AS
SELECT
    s.supplier_id,
    s.supplier_name,
    s.country_code,
    s.city,
    s.payment_terms_code,
    s.payment_terms_days,
    s.currency_code,
    s.lead_time_days,
    s.reliability_score,
    s.risk_tier,
    s.procurement_category,
    s.is_preferred
FROM silver.suppliers s;

CREATE OR REPLACE TABLE gold.dim_customer AS
SELECT
    customer_id,
    customer_name,
    country_code,
    city,
    sales_location_id,
    payment_terms_code,
    payment_terms_days,
    segment,
    credit_limit_eur,
    currency_code
FROM silver.customers;

CREATE OR REPLACE TABLE gold.dim_material AS
SELECT
    m.material_id,
    m.material_name,
    m.category_id,
    c.category_name,
    c.procurement_type,
    m.base_uom,
    m.standard_cost_eur,
    m.list_price_eur,
    m.reorder_point,
    m.safety_stock,
    m.lead_time_days,
    m.abc_class
FROM silver.materials m
LEFT JOIN silver.material_categories c ON m.category_id = c.category_id;

CREATE OR REPLACE TABLE gold.dim_warehouse AS
SELECT warehouse_id, warehouse_name, location_id, capacity_units, company_id
FROM silver.warehouses;

-- Grain: one row per purchase order item
CREATE OR REPLACE TABLE gold.fact_procurement AS
SELECT
    poi.po_item_id,
    po.purchase_order_id,
    po.requisition_id,
    po.supplier_id,
    poi.material_id,
    po.warehouse_id,
    po.location_id,
    po.cost_center_id,
    po.order_date,
    po.promised_date,
    po.currency_code,
    poi.quantity_ordered,
    poi.unit_price,
    poi.line_amount,
    poi.line_amount_eur,
    po.status,
    po.contract_id,
    po.maverick_flag,
    gr.quantity_received,
    gr.receipt_date,
    CASE WHEN gr.receipt_date IS NULL THEN NULL
         ELSE DATE_DIFF('day', po.order_date, gr.receipt_date) END AS actual_lead_time_days,
    CASE WHEN gr.receipt_date IS NOT NULL AND gr.receipt_date <= po.promised_date THEN 1 ELSE 0 END AS on_time_flag,
    CASE WHEN po.contract_id IS NULL THEN 1 ELSE 0 END AS off_contract_flag
FROM silver.purchase_order_items poi
JOIN silver.purchase_orders po ON poi.purchase_order_id = po.purchase_order_id
LEFT JOIN (
    SELECT po_item_id, SUM(quantity_received) AS quantity_received, MIN(receipt_date) AS receipt_date
    FROM silver.goods_receipts
    GROUP BY po_item_id
) gr ON poi.po_item_id = gr.po_item_id;

-- Grain: one row per supplier
CREATE OR REPLACE TABLE gold.fact_supplier_performance AS
SELECT
    s.supplier_id,
    COUNT(DISTINCT po.purchase_order_id) AS purchase_order_count,
    COALESCE(SUM(po.order_amount_eur), 0) AS spend_eur,
    AVG(CASE WHEN fp.on_time_flag = 1 THEN 1.0 ELSE 0.0 END) AS on_time_delivery_rate,
    AVG(fp.actual_lead_time_days) AS avg_lead_time_days,
    AVG(CASE WHEN fp.quantity_received IS NULL THEN 0
             WHEN fp.quantity_ordered = 0 THEN 0
             ELSE LEAST(fp.quantity_received / fp.quantity_ordered, 1) END) AS fill_rate,
    COALESCE(qi.incident_count, 0) AS quality_incident_count,
    COALESCE(qi.defect_qty, 0) AS defect_qty,
    s.reliability_score,
    s.risk_tier
FROM silver.suppliers s
LEFT JOIN silver.purchase_orders po ON s.supplier_id = po.supplier_id
LEFT JOIN gold.fact_procurement fp ON po.purchase_order_id = fp.purchase_order_id
LEFT JOIN (
    SELECT supplier_id, COUNT(*) AS incident_count, SUM(defect_qty) AS defect_qty
    FROM silver.quality_incidents
    GROUP BY supplier_id
) qi ON s.supplier_id = qi.supplier_id
GROUP BY s.supplier_id, qi.incident_count, qi.defect_qty, s.reliability_score, s.risk_tier;

-- Grain: one row per sales order item
CREATE OR REPLACE TABLE gold.fact_sales AS
SELECT
    soi.so_item_id,
    so.sales_order_id,
    so.customer_id,
    soi.material_id,
    so.location_id,
    so.warehouse_id,
    so.order_date,
    so.promised_date,
    soi.quantity_ordered,
    soi.unit_price_eur,
    soi.line_amount_eur,
    so.status,
    sh.quantity_shipped,
    sh.ship_date,
    CASE WHEN sh.quantity_shipped IS NULL THEN 0
         WHEN soi.quantity_ordered = 0 THEN 0
         ELSE LEAST(sh.quantity_shipped / soi.quantity_ordered, 1) END AS fulfillment_rate,
    m.standard_cost_eur * soi.quantity_ordered AS cogs_eur,
    soi.line_amount_eur - (m.standard_cost_eur * soi.quantity_ordered) AS gross_profit_eur
FROM silver.sales_order_items soi
JOIN silver.sales_orders so ON soi.sales_order_id = so.sales_order_id
LEFT JOIN (
    SELECT so_item_id, SUM(quantity_shipped) AS quantity_shipped, MIN(ship_date) AS ship_date
    FROM silver.shipments
    GROUP BY so_item_id
) sh ON soi.so_item_id = sh.so_item_id
LEFT JOIN silver.materials m ON soi.material_id = m.material_id
WHERE so.status <> 'Cancelled';

-- Grain: one row per inventory movement
CREATE OR REPLACE TABLE gold.fact_inventory_movements AS
SELECT
    movement_id,
    material_id,
    warehouse_id,
    movement_type,
    quantity,
    movement_date,
    reference_document,
    unit_cost_eur,
    quantity * unit_cost_eur AS movement_value_eur
FROM silver.inventory_movements;

-- Grain: one row per material, warehouse, snapshot date
CREATE OR REPLACE TABLE gold.fact_inventory_snapshots AS
SELECT
    snapshot_date,
    material_id,
    warehouse_id,
    on_hand_qty,
    unit_cost_eur,
    inventory_value_eur
FROM silver.inventory_snapshots;

-- Current stock is derived from movements, never from summing snapshots.
CREATE OR REPLACE TABLE gold.inventory_current AS
SELECT
    material_id,
    warehouse_id,
    SUM(quantity) AS on_hand_qty,
    AVG(unit_cost_eur) AS unit_cost_eur,
    SUM(quantity) * AVG(unit_cost_eur) AS inventory_value_eur,
    MAX(movement_date) AS last_movement_date
FROM silver.inventory_movements
GROUP BY material_id, warehouse_id;

-- Grain: one row per GL entry
CREATE OR REPLACE TABLE gold.fact_finance AS
SELECT
    gl_entry_id,
    posting_date,
    document_type,
    document_id,
    account_code,
    account_name,
    debit_amount,
    credit_amount,
    currency_code,
    amount_eur,
    cost_center_id,
    location_id,
    company_id,
    CASE WHEN account_code LIKE '4%' THEN credit_amount - debit_amount ELSE 0 END AS revenue_eur,
    CASE WHEN account_code LIKE '5%' OR account_code LIKE '6%' THEN debit_amount - credit_amount ELSE 0 END AS expense_eur
FROM silver.general_ledger_entries;

-- Grain: one row per supplier invoice
CREATE OR REPLACE TABLE gold.fact_invoice_matching AS
SELECT
    i.invoice_id,
    i.invoice_number,
    i.supplier_id,
    i.purchase_order_id,
    i.invoice_date,
    i.net_amount_eur,
    i.status,
    po.order_amount_eur,
    COALESCE(gr.received_qty, 0) AS received_qty,
    COALESCE(ii.invoiced_qty, 0) AS invoiced_qty,
    COALESCE(poi.ordered_qty, 0) AS ordered_qty
FROM silver.supplier_invoices i
LEFT JOIN silver.purchase_orders po ON i.purchase_order_id = po.purchase_order_id
LEFT JOIN (
    SELECT purchase_order_id, SUM(quantity_received) AS received_qty
    FROM silver.goods_receipts GROUP BY purchase_order_id
) gr ON i.purchase_order_id = gr.purchase_order_id
LEFT JOIN (
    SELECT invoice_id, SUM(quantity_invoiced) AS invoiced_qty
    FROM silver.supplier_invoice_items GROUP BY invoice_id
) ii ON i.invoice_id = ii.invoice_id
LEFT JOIN (
    SELECT purchase_order_id, SUM(quantity_ordered) AS ordered_qty
    FROM silver.purchase_order_items GROUP BY purchase_order_id
) poi ON i.purchase_order_id = poi.purchase_order_id;

-- Grain: one row per process case
CREATE OR REPLACE TABLE gold.fact_process_performance AS
SELECT
    case_id,
    process_type,
    MIN(timestamp) AS case_start,
    MAX(timestamp) AS case_end,
    DATE_DIFF('hour', MIN(timestamp), MAX(timestamp)) / 24.0 AS throughput_days,
    COUNT(*) AS event_count,
    COUNT(DISTINCT activity) AS distinct_activities,
    MAX(transaction_value) AS transaction_value,
    MAX(business_location) AS business_location
FROM silver.process_events
GROUP BY case_id, process_type;
"""


def build_gold_layer(profile_name: str) -> None:
    settings = get_settings()
    gold_dir = settings.resolve(settings.gold_dir) / profile_name
    gold_dir.mkdir(parents=True, exist_ok=True)
    with get_connection(read_only=False) as conn:
        conn.execute(GOLD_SQL)
        tables = [
            "dim_date",
            "dim_company",
            "dim_location",
            "dim_cost_center",
            "dim_currency",
            "dim_supplier",
            "dim_customer",
            "dim_material",
            "dim_warehouse",
            "fact_procurement",
            "fact_supplier_performance",
            "fact_sales",
            "fact_inventory_movements",
            "fact_inventory_snapshots",
            "inventory_current",
            "fact_finance",
            "fact_invoice_matching",
            "fact_process_performance",
        ]
        for table in tables:
            df = conn.execute(f"SELECT * FROM gold.{table}").df()
            df.to_parquet(gold_dir / f"{table}.parquet", index=False)
            logger.info("Built gold.%s rows=%s", table, len(df))
