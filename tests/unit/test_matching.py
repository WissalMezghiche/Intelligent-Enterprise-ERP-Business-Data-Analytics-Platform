import pandas as pd

from enterpriseiq.business_rules.three_way_match import match_invoice


def _frames():
    po_items = pd.DataFrame(
        [
            {
                "purchase_order_id": "PO-1",
                "po_item_id": "PO-1-01",
                "material_id": "MAT-1",
                "quantity_ordered": 10,
                "unit_price": 5.0,
                "line_amount": 50.0,
                "currency_code": "EUR",
            }
        ]
    )
    gr_items = pd.DataFrame(
        [{"purchase_order_id": "PO-1", "po_item_id": "PO-1-01", "quantity_received": 10}]
    )
    invoice_items = pd.DataFrame(
        [
            {
                "invoice_id": "INV-1",
                "material_id": "MAT-1",
                "quantity_invoiced": 10,
                "unit_price": 5.0,
                "line_amount": 50.0,
            }
        ]
    )
    invoice = {
        "invoice_id": "INV-1",
        "invoice_number": "N-1",
        "purchase_order_id": "PO-1",
        "supplier_id": "SUP-1",
        "net_amount": 50.0,
        "currency_code": "EUR",
    }
    return invoice, po_items, gr_items, invoice_items


def test_matched_invoice():
    invoice, po_items, gr_items, invoice_items = _frames()
    result = match_invoice(invoice, po_items, gr_items, invoice_items, set())
    assert result.status == "Matched"


def test_price_discrepancy():
    invoice, po_items, gr_items, invoice_items = _frames()
    invoice_items.loc[0, "unit_price"] = 7.0
    invoice_items.loc[0, "line_amount"] = 70.0
    result = match_invoice(invoice, po_items, gr_items, invoice_items, set(), price_tolerance=0.02)
    assert result.status in {"Price discrepancy", "Manual review required"}
    assert any("unit price" in e.lower() or "price" in e.lower() for e in result.explanations)


def test_missing_goods_receipt():
    invoice, po_items, _, invoice_items = _frames()
    result = match_invoice(invoice, po_items, pd.DataFrame(), invoice_items, set())
    assert result.status in {"Missing goods receipt", "Manual review required"}


def test_duplicate_invoice():
    invoice, po_items, gr_items, invoice_items = _frames()
    result = match_invoice(invoice, po_items, gr_items, invoice_items, {"N-1"})
    assert result.status in {"Duplicate invoice", "Manual review required"}


def test_quantity_discrepancy():
    invoice, po_items, gr_items, invoice_items = _frames()
    invoice_items.loc[0, "quantity_invoiced"] = 15
    result = match_invoice(invoice, po_items, gr_items, invoice_items, set(), quantity_tolerance=0.0)
    assert result.status in {"Quantity discrepancy", "Manual review required"}
