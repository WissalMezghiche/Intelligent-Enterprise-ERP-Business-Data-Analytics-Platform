# dbt Lineage

```mermaid
flowchart LR
  silver_po[silver.purchase_orders] --> stg_po[stg_purchase_orders]
  silver_poi[silver.purchase_order_items] --> stg_poi[stg_purchase_order_items]
  stg_po --> int_proc[int_procurement_items]
  stg_poi --> int_proc
  int_proc --> mart_proc[mart_procurement_spend]
  silver_so[silver.sales_orders] --> stg_so[stg_sales_orders]
  silver_soi[silver.sales_order_items] --> stg_soi[stg_sales_order_items]
  stg_so --> int_sales[int_sales_items]
  stg_soi --> int_sales
  int_sales --> mart_sales[mart_sales_performance]
  silver_gl[silver.general_ledger_entries] --> stg_gl[stg_gl]
  stg_gl --> mart_fin[mart_finance_monthly]
```
