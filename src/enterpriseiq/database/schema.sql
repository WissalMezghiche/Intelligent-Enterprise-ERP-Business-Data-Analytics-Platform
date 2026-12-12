-- EnterpriseIQ analytical warehouse schema
-- Educational simulation for RheinWorks Industrial Group.
-- This is not a legally compliant accounting system.

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS quality;
CREATE SCHEMA IF NOT EXISTS ml;
CREATE SCHEMA IF NOT EXISTS governance;
CREATE SCHEMA IF NOT EXISTS meta;

-- Master data (silver)
-- companies, business_locations, departments, cost_centers, suppliers,
-- supplier_contracts, customers, materials, material_categories, warehouses,
-- employees, currency_rates, calendar

-- Transactional entities (silver)
-- purchase_requisitions, purchase_orders, purchase_order_items, goods_receipts,
-- supplier_invoices, supplier_invoice_items, supplier_payments, sales_orders,
-- sales_order_items, shipments, customer_invoices, customer_payments,
-- inventory_movements, inventory_snapshots, general_ledger_entries, budgets,
-- quality_incidents, process_events

-- Gold dimensions
-- dim_date, dim_supplier, dim_customer, dim_material, dim_warehouse,
-- dim_company, dim_location, dim_cost_center, dim_currency

-- Gold facts
-- fact_procurement, fact_supplier_performance, fact_sales,
-- fact_inventory_movements, fact_inventory_snapshots, fact_finance,
-- fact_invoice_matching, fact_process_performance
