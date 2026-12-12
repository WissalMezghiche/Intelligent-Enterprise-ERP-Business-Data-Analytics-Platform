select *
from {{ ref('mart_procurement_spend') }}
where spend_eur < 0
