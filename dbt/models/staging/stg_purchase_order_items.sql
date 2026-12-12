select
    po_item_id,
    purchase_order_id,
    material_id,
    quantity_ordered,
    unit_price,
    line_amount_eur,
    currency_code
from {{ source('silver', 'purchase_order_items') }}
