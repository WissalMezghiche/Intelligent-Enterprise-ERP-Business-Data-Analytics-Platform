import pytest

from enterpriseiq.data_generation.generator import generate_erp_dataset
from enterpriseiq.database.connection import query_df


@pytest.mark.integration
def test_generation_is_reproducible():
    a = generate_erp_dataset("small")
    b = generate_erp_dataset("small")
    assert len(a["purchase_orders"]) == len(b["purchase_orders"])
    assert a["purchase_orders"]["purchase_order_id"].tolist() == b["purchase_orders"]["purchase_order_id"].tolist()
    assert a["purchase_orders"]["order_amount_eur"].sum() == b["purchase_orders"]["order_amount_eur"].sum()


@pytest.mark.integration
def test_pipeline_builds_gold_tables(prepared_platform):
    sales = query_df("SELECT COUNT(*) AS n FROM gold.fact_sales")
    proc = query_df("SELECT COUNT(*) AS n FROM gold.fact_procurement")
    assert int(sales.iloc[0]["n"]) > 0
    assert int(proc.iloc[0]["n"]) > 0
    products = query_df("SELECT COUNT(*) AS n FROM governance.data_products")
    assert int(products.iloc[0]["n"]) >= 6


@pytest.mark.integration
def test_financial_journal_balance(prepared_platform):
    unbalanced = query_df(
        """
        SELECT document_id
        FROM silver.general_ledger_entries
        GROUP BY document_id
        HAVING ABS(SUM(debit_amount) - SUM(credit_amount)) > 0.05
        """
    )
    assert unbalanced.empty


@pytest.mark.integration
def test_quarantine_keeps_invalid_records(prepared_platform):
    quarantine = query_df("SELECT * FROM quality.quarantine")
    assert not quarantine.empty
    reasons = set(quarantine["rejection_reason"])
    assert "invalid_currency_code" in reasons or "missing_supplier_reference" in reasons
