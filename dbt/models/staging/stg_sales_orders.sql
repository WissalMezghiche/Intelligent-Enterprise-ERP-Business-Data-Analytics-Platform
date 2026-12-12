select
    sales_order_id,
    customer_id,
    location_id,
    warehouse_id,
    order_date,
    order_amount_eur,
    status
from {{ source('silver', 'sales_orders') }}
where status <> 'Cancelled'
