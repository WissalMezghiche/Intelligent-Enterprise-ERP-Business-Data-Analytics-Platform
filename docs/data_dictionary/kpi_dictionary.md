# KPI Dictionary

| KPI | Definition | Formula | Source |
|---|---|---|---|
| Total revenue | Sales line amounts excluding cancelled orders | SUM(fact_sales.line_amount_eur) | gold.fact_sales |
| Procurement spend | Purchase order item amounts in EUR | SUM(fact_procurement.line_amount_eur) | gold.fact_procurement |
| Gross profit | Revenue minus standard cost of ordered quantities | SUM(gross_profit_eur) | gold.fact_sales |
| Gross margin | Gross profit divided by revenue | gross_profit / total_revenue | gold.fact_sales |
| Inventory value | Current on-hand quantity times average unit cost | SUM(inventory_current.inventory_value_eur) | gold.inventory_current |
| Open purchase orders | Purchase orders with status Open | COUNT | silver.purchase_orders |
| Supplier OTD | Share of received items on or before promised date | AVG(on_time_flag) | gold.fact_procurement |
| Overdue invoices | Unpaid supplier invoices past due date | COUNT | silver.supplier_invoices |
| Data quality score | Weighted pass rate across six quality dimensions | sum(weight * pass_rate) | quality.results |

The same registry is used by dashboards, the API, and the assistant.
