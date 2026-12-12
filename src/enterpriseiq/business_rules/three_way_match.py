"""Three-way invoice matching engine: purchase order, goods receipt, supplier invoice."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

import pandas as pd

from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection, query_df


@dataclass
class MatchResult:
    invoice_id: str
    invoice_number: str
    purchase_order_id: str | None
    supplier_id: str | None
    status: str
    explanations: list[str] = field(default_factory=list)
    ordered_qty: float = 0.0
    received_qty: float = 0.0
    invoiced_qty: float = 0.0
    po_unit_price: float | None = None
    invoice_unit_price: float | None = None
    po_amount: float = 0.0
    invoice_amount: float = 0.0
    currency_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["explanations"] = " | ".join(self.explanations)
        return payload


def match_invoice(
    invoice: dict[str, Any],
    po_items: pd.DataFrame,
    gr_items: pd.DataFrame,
    invoice_items: pd.DataFrame,
    duplicate_numbers: set[str],
    price_tolerance: float | None = None,
    quantity_tolerance: float | None = None,
) -> MatchResult:
    settings = get_settings()
    price_tolerance = settings.price_tolerance if price_tolerance is None else price_tolerance
    quantity_tolerance = settings.qty_tolerance if quantity_tolerance is None else quantity_tolerance

    invoice_id = str(invoice.get("invoice_id"))
    invoice_number = str(invoice.get("invoice_number"))
    po_id = invoice.get("purchase_order_id")
    supplier_id = invoice.get("supplier_id")
    explanations: list[str] = []
    statuses: list[str] = []

    if invoice_number in duplicate_numbers:
        statuses.append("Duplicate invoice")
        explanations.append(f"Invoice number {invoice_number} appears more than once.")

    if not po_id or pd.isna(po_id):
        statuses.append("Manual review required")
        explanations.append("Invoice has no purchase order reference.")
        return MatchResult(
            invoice_id=invoice_id,
            invoice_number=invoice_number,
            purchase_order_id=None,
            supplier_id=supplier_id,
            status="Manual review required",
            explanations=explanations,
            invoice_amount=float(invoice.get("net_amount") or 0),
            currency_code=invoice.get("currency_code"),
        )

    po_slice = po_items[po_items["purchase_order_id"] == po_id]
    gr_slice = gr_items[gr_items["purchase_order_id"] == po_id] if not gr_items.empty else pd.DataFrame()
    inv_slice = invoice_items[invoice_items["invoice_id"] == invoice_id]

    if po_slice.empty:
        statuses.append("Manual review required")
        explanations.append(f"Purchase order {po_id} was not found.")
    if inv_slice.empty:
        statuses.append("Manual review required")
        explanations.append("Invoice has no line items.")

    ordered_qty = float(po_slice["quantity_ordered"].sum()) if not po_slice.empty else 0.0
    received_qty = float(gr_slice["quantity_received"].sum()) if not gr_slice.empty else 0.0
    invoiced_qty = float(inv_slice["quantity_invoiced"].sum()) if not inv_slice.empty else 0.0
    po_amount = float(po_slice["line_amount"].sum()) if not po_slice.empty else 0.0
    invoice_amount = float(inv_slice["line_amount"].sum()) if not inv_slice.empty else float(invoice.get("net_amount") or 0)
    po_price = float(po_slice["unit_price"].mean()) if not po_slice.empty else None
    inv_price = float(inv_slice["unit_price"].mean()) if not inv_slice.empty else None
    currency = invoice.get("currency_code")
    po_currency = po_slice["currency_code"].iloc[0] if not po_slice.empty and "currency_code" in po_slice.columns else None

    if gr_slice.empty:
        statuses.append("Missing goods receipt")
        explanations.append(f"No goods receipt exists for purchase order {po_id}.")

    if po_currency and currency and str(po_currency) != str(currency):
        statuses.append("Manual review required")
        explanations.append(f"Currency mismatch: PO {po_currency} vs invoice {currency}.")

    if po_price is not None and inv_price is not None and po_price != 0:
        price_delta = abs(inv_price - po_price) / abs(po_price)
        if price_delta > price_tolerance:
            statuses.append("Price discrepancy")
            explanations.append(
                f"Invoice unit price {inv_price:.2f} differs from PO unit price {po_price:.2f} by {price_delta:.1%}."
            )

    if ordered_qty > 0 and invoiced_qty - ordered_qty > max(quantity_tolerance * ordered_qty, 0.001):
        statuses.append("Quantity discrepancy")
        explanations.append(
            f"Invoiced quantity {invoiced_qty:.2f} exceeds ordered quantity {ordered_qty:.2f}."
        )
    elif received_qty > 0 and invoiced_qty - received_qty > max(quantity_tolerance * received_qty, 0.001):
        statuses.append("Quantity discrepancy")
        explanations.append(
            f"Invoiced quantity {invoiced_qty:.2f} exceeds received quantity {received_qty:.2f}."
        )
    elif received_qty > 0 and invoiced_qty < received_qty:
        explanations.append(
            f"Partial invoice accepted: invoiced {invoiced_qty:.2f} of received {received_qty:.2f}."
        )

    if not po_slice.empty and not inv_slice.empty:
        po_materials = set(po_slice["material_id"].astype(str))
        inv_materials = set(inv_slice["material_id"].astype(str))
        if po_materials != inv_materials:
            statuses.append("Manual review required")
            explanations.append("Material identifiers on the invoice do not match the purchase order.")

    if not statuses:
        status = "Matched"
        explanations.append("Purchase order, goods receipt, and invoice are within configured tolerances.")
    elif len(set(statuses)) > 1:
        status = "Manual review required"
        explanations.append("Multiple matching exceptions require analyst review.")
    else:
        status = statuses[0]

    return MatchResult(
        invoice_id=invoice_id,
        invoice_number=invoice_number,
        purchase_order_id=str(po_id),
        supplier_id=str(supplier_id) if supplier_id is not None else None,
        status=status,
        explanations=explanations,
        ordered_qty=ordered_qty,
        received_qty=received_qty,
        invoiced_qty=invoiced_qty,
        po_unit_price=po_price,
        invoice_unit_price=inv_price,
        po_amount=po_amount,
        invoice_amount=invoice_amount,
        currency_code=currency,
    )


def run_three_way_matching() -> pd.DataFrame:
    invoices = query_df("SELECT * FROM silver.supplier_invoices", read_only=True)
    po_items = query_df("SELECT * FROM silver.purchase_order_items", read_only=True)
    gr_items = query_df("SELECT * FROM silver.goods_receipts", read_only=True)
    invoice_items = query_df("SELECT * FROM silver.supplier_invoice_items", read_only=True)
    duplicate_numbers = set(
        invoices.loc[invoices["invoice_number"].duplicated(keep=False), "invoice_number"].astype(str)
    )
    results = [
        match_invoice(row._asdict() if hasattr(row, "_asdict") else row.to_dict(), po_items, gr_items, invoice_items, duplicate_numbers).to_dict()
        for _, row in invoices.iterrows()
    ]
    df = pd.DataFrame(results)
    with get_connection(read_only=False) as conn:
        conn.register("match_df", df)
        conn.execute("CREATE OR REPLACE TABLE gold.invoice_match_results AS SELECT * FROM match_df")
        conn.unregister("match_df")
    return df
