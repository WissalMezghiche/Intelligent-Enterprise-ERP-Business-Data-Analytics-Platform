select
    i.po_item_id,
    i.purchase_order_id,
    p.supplier_id,
    i.material_id,
    p.location_id,
    p.order_date,
    i.quantity_ordered,
    i.line_amount_eur,
    p.status
from {{ ref('stg_purchase_order_items') }} i
join {{ ref('stg_purchase_orders') }} p
  on i.purchase_order_id = p.purchase_order_id
