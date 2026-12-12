select
    i.so_item_id,
    i.sales_order_id,
    s.customer_id,
    i.material_id,
    s.location_id,
    s.order_date,
    i.quantity_ordered,
    i.line_amount_eur
from {{ ref('stg_sales_order_items') }} i
join {{ ref('stg_sales_orders') }} s
  on i.sales_order_id = s.sales_order_id
