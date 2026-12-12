# Data Dictionary

## Master data

| Table | Grain | Key columns |
|---|---|---|
| companies | company | company_id, company_name, currency_code |
| business_locations | location | location_id, city, country_code, business_unit |
| departments | department | department_id, department_name, location_id |
| cost_centers | cost center | cost_center_id, department_id, location_id |
| suppliers | supplier | supplier_id, reliability_score, lead_time_days, payment_terms_code |
| supplier_contracts | contract | contract_id, supplier_id, contract_start, contract_end |
| customers | customer | customer_id, segment, sales_location_id |
| materials | material | material_id, category_id, standard_cost_eur, reorder_point |
| material_categories | category | category_id, category_name |
| warehouses | warehouse | warehouse_id, location_id, capacity_units |
| employees | employee | employee_id, department_id, location_id |
| currency_rates | date and currency pair | rate_date, from_currency, to_currency, rate |
| calendar | date | calendar_date, fiscal_period, is_business_day |

## Transactions

| Table | Grain | Key columns |
|---|---|---|
| purchase_requisitions | requisition | requisition_id, created_at, approved_at, status |
| purchase_orders | purchase order | purchase_order_id, supplier_id, order_date, promised_date, status |
| purchase_order_items | PO line | po_item_id, material_id, quantity_ordered, unit_price |
| goods_receipts | receipt line | goods_receipt_id, po_item_id, quantity_received, receipt_date |
| supplier_invoices | invoice | invoice_id, invoice_number, purchase_order_id, net_amount, due_date |
| supplier_invoice_items | invoice line | invoice_item_id, quantity_invoiced, unit_price |
| supplier_payments | payment | payment_id, invoice_id, payment_date, amount_eur |
| sales_orders | sales order | sales_order_id, customer_id, order_date, status |
| sales_order_items | SO line | so_item_id, material_id, quantity_ordered, line_amount_eur |
| shipments | shipment line | shipment_id, quantity_shipped, ship_date |
| customer_invoices | customer invoice | customer_invoice_id, due_date, status |
| customer_payments | customer payment | customer_payment_id, days_late |
| inventory_movements | movement | movement_id, movement_type, quantity, movement_date |
| inventory_snapshots | material-warehouse-date | snapshot_date, on_hand_qty, inventory_value_eur |
| general_ledger_entries | journal line | gl_entry_id, account_code, debit_amount, credit_amount |
| budgets | cost center month | budget_id, fiscal_period, budget_amount_eur |
| quality_incidents | incident | incident_id, supplier_id, severity, defect_qty |
| process_events | event | event_id, case_id, activity, timestamp, process_type |

## Gold facts and grain

| Fact | Grain |
|---|---|
| fact_procurement | purchase order item |
| fact_supplier_performance | supplier |
| fact_sales | sales order item |
| fact_inventory_movements | inventory movement |
| fact_inventory_snapshots | material, warehouse, snapshot date |
| inventory_current | material and warehouse current balance |
| fact_finance | GL entry |
| fact_invoice_matching | supplier invoice |
| fact_process_performance | process case |

Current inventory is calculated from movements. Historical snapshots are not summed to produce current stock.

## Standards

- Surrogate or business keys are stored as stable string identifiers.
- Timestamps are timezone-naive analytical timestamps derived from business calendars.
- Monetary analytics use EUR after conversion where source currency differs.
- Invalid records are quarantined with a rejection reason.
