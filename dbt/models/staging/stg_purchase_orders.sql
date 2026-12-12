select
    purchase_order_id,
    requisition_id,
    supplier_id,
    warehouse_id,
    location_id,
    cost_center_id,
    order_date,
    promised_date,
    currency_code,
    order_amount_eur,
    status,
    contract_id,
    maverick_flag
from {{ source('silver', 'purchase_orders') }}
