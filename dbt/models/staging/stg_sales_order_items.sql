select
    so_item_id,
    sales_order_id,
    material_id,
    quantity_ordered,
    unit_price_eur,
    line_amount_eur
from {{ source('silver', 'sales_order_items') }}
