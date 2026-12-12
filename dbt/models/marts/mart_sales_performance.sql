-- Grain: one row per customer and location
select
    customer_id,
    location_id,
    count(distinct sales_order_id) as order_count,
    sum(line_amount_eur) as revenue_eur
from {{ ref('int_sales_items') }}
group by 1, 2
