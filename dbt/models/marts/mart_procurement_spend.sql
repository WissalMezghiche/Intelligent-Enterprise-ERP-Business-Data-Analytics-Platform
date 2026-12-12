-- Grain: one row per supplier and location
select
    supplier_id,
    location_id,
    count(distinct purchase_order_id) as purchase_order_count,
    sum(line_amount_eur) as spend_eur
from {{ ref('int_procurement_items') }}
group by 1, 2
