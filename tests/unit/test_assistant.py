
from enterpriseiq.assistant.engine import FORBIDDEN, _detect_intent


def test_intent_procurement_spend():
    assert _detect_intent("What was our procurement spend last month?") == "procurement_spend"


def test_intent_supplier_risk():
    assert _detect_intent("Which suppliers have the highest delivery risk?") == "supplier_risk"


def test_intent_inventory():
    assert _detect_intent("Which warehouse has the most excess inventory?") == "excess_inventory"


def test_forbidden_sql_rejected():
    assert FORBIDDEN.search("DROP TABLE suppliers")
    assert FORBIDDEN.search("delete from invoices")


def test_safe_question_not_forbidden():
    assert FORBIDDEN.search("Compare revenue and budget for Mannheim") is None
