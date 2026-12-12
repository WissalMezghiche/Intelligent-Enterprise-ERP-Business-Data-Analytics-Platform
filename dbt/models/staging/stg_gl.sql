select
    gl_entry_id,
    posting_date,
    document_id,
    account_code,
    debit_amount,
    credit_amount,
    cost_center_id,
    location_id
from {{ source('silver', 'general_ledger_entries') }}
