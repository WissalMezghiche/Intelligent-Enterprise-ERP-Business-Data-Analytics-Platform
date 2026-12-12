-- Grain: one row per month and account
select
    date_trunc('month', posting_date) as posting_month,
    account_code,
    sum(debit_amount) as debit_amount,
    sum(credit_amount) as credit_amount
from {{ ref('stg_gl') }}
group by 1, 2
