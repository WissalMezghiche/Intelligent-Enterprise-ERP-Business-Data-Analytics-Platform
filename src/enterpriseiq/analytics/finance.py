"""Financial analytics with reconciliation-oriented queries."""

from __future__ import annotations

import pandas as pd

from enterpriseiq.database.connection import query_df


def finance_summary() -> dict:
    revenue = query_df("SELECT COALESCE(SUM(line_amount_eur),0) AS revenue, COALESCE(SUM(cogs_eur),0) AS cogs, COALESCE(SUM(gross_profit_eur),0) AS gp FROM gold.fact_sales")
    gl_revenue = query_df("SELECT COALESCE(SUM(credit_amount - debit_amount),0) AS revenue FROM gold.fact_finance WHERE account_code = '400000'")
    opex = query_df("SELECT COALESCE(SUM(expense_eur),0) AS opex FROM gold.fact_finance WHERE account_code LIKE '6%'")
    rec = revenue.iloc[0].to_dict()
    rec["gl_revenue"] = float(gl_revenue.iloc[0]["revenue"])
    rec["operating_expense"] = float(opex.iloc[0]["opex"])
    rec["gross_margin"] = (rec["gp"] / rec["revenue"]) if rec["revenue"] else 0
    rec["revenue_reconciliation_delta"] = float(rec["revenue"]) - float(rec["gl_revenue"])
    return rec


def monthly_trends() -> pd.DataFrame:
    return query_df(
        """
        SELECT DATE_TRUNC('month', order_date) AS month,
               SUM(line_amount_eur) AS revenue,
               SUM(gross_profit_eur) AS gross_profit
        FROM gold.fact_sales
        GROUP BY 1
        ORDER BY 1
        """
    )


def budget_variance() -> pd.DataFrame:
    return query_df(
        """
        SELECT
            b.fiscal_year,
            b.fiscal_period,
            b.cost_center_id,
            SUM(b.budget_amount_eur) AS budget_eur,
            COALESCE(SUM(f.expense_eur),0) AS actual_eur,
            SUM(b.budget_amount_eur) - COALESCE(SUM(f.expense_eur),0) AS variance_eur
        FROM silver.budgets b
        LEFT JOIN gold.fact_finance f
          ON b.cost_center_id = f.cost_center_id
         AND YEAR(f.posting_date) = b.fiscal_year
         AND MONTH(f.posting_date) = b.fiscal_period
         AND f.account_code LIKE '6%'
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3
        """
    )


def ap_aging() -> pd.DataFrame:
    return query_df(
        """
        SELECT
            i.invoice_id,
            i.supplier_id,
            i.due_date,
            i.net_amount_eur,
            DATE_DIFF('day', i.due_date, (SELECT MAX(posting_date) FROM silver.general_ledger_entries)) AS days_overdue
        FROM silver.supplier_invoices i
        LEFT JOIN silver.supplier_payments p ON i.invoice_id = p.invoice_id
        WHERE p.payment_id IS NULL AND i.status <> 'Rejected'
        """
    )


def ar_aging() -> pd.DataFrame:
    return query_df(
        """
        SELECT
            customer_invoice_id,
            customer_id,
            due_date,
            net_amount_eur,
            DATE_DIFF('day', due_date, (SELECT MAX(posting_date) FROM silver.general_ledger_entries)) AS days_overdue
        FROM silver.customer_invoices
        WHERE status = 'Open'
        """
    )


def cost_center_performance() -> pd.DataFrame:
    return query_df(
        """
        SELECT cost_center_id, SUM(expense_eur) AS expense_eur, SUM(revenue_eur) AS revenue_eur
        FROM gold.fact_finance
        GROUP BY 1
        ORDER BY expense_eur DESC
        """
    )
