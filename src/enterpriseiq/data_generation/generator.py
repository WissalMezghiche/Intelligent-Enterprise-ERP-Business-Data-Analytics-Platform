"""Deterministic synthetic ERP data generator for RheinWorks Industrial Group."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings, load_profile
from enterpriseiq.data_generation.constants import (
    CURRENCIES,
    CUSTOMER_COUNTRIES,
    DEPARTMENT_NAMES,
    GL_ACCOUNTS,
    LOCATIONS,
    MATERIAL_CATEGORIES,
    PAYMENT_TERMS,
    PROCUREMENT_CATEGORIES,
    SUPPLIER_COUNTRIES,
)

logger = get_logger(__name__)

FIRST_NAMES = [
    "Anna", "Lukas", "Sophie", "Jonas", "Marie", "Felix", "Laura", "Paul",
    "Emma", "Leon", "Clara", "Max", "Nina", "Tim", "Julia", "Ben",
]
LAST_NAMES = [
    "Mueller", "Schmidt", "Schneider", "Fischer", "Weber", "Wagner", "Becker",
    "Hoffmann", "Koch", "Richter", "Klein", "Wolf", "Neumann", "Schwarz",
]


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def _choice(rng: np.random.Generator, values: list[Any], size: int | None = None, p=None):
    return rng.choice(values, size=size, p=p)


def _ids(prefix: str, n: int, width: int = 5) -> list[str]:
    return [f"{prefix}-{i:0{width}d}" for i in range(1, n + 1)]


def _business_days(start: date, end: date) -> pd.DatetimeIndex:
    return pd.bdate_range(start, end)


def _random_dates(rng: np.random.Generator, days: pd.DatetimeIndex, n: int) -> pd.Series:
    idx = rng.integers(0, len(days), size=n)
    return pd.Series(days[idx])


def _seasonal_weight(ts: pd.Timestamp) -> float:
    month = ts.month
    if month in (3, 4, 5, 9, 10):
        return 1.25
    if month in (7, 8, 12):
        return 0.80
    return 1.00


def generate_erp_dataset(profile_name: str | None = None) -> dict[str, pd.DataFrame]:
    settings = get_settings()
    profile = load_profile(profile_name or settings.profile)
    seed = int(profile["seed"])
    rng = _rng(seed)
    logger.info("Generating synthetic ERP dataset with profile=%s seed=%s", profile["name"], seed)

    end_date = date(2025, 12, 31)
    start_date = date(end_date.year - (profile["history_months"] // 12), 1, 1)
    if profile["history_months"] % 12:
        start_month = 12 - (profile["history_months"] % 12) + 1
        start_date = date(end_date.year - (profile["history_months"] // 12) - 1, start_month, 1)
    calendar_days = pd.date_range(start_date, end_date, freq="D")
    business_days = _business_days(start_date, end_date)

    tables: dict[str, pd.DataFrame] = {}
    tables["companies"] = pd.DataFrame(
        [
            {
                "company_id": "RW01",
                "company_name": "RheinWorks Industrial Group",
                "legal_form": "GmbH",
                "country_code": "DE",
                "currency_code": "EUR",
                "headquarters_location_id": "LOC-MA",
            }
        ]
    )
    tables["business_locations"] = pd.DataFrame(LOCATIONS)
    tables["business_locations"]["company_id"] = "RW01"

    n_dept = int(profile["n_departments"])
    dept_names = DEPARTMENT_NAMES[:n_dept]
    departments = []
    for i, name in enumerate(dept_names, start=1):
        loc = LOCATIONS[(i - 1) % len(LOCATIONS)]
        departments.append(
            {
                "department_id": f"DEP-{i:03d}",
                "department_name": name,
                "location_id": loc["location_id"],
                "company_id": "RW01",
            }
        )
    tables["departments"] = pd.DataFrame(departments)

    n_cc = int(profile["n_cost_centers"])
    cost_centers = []
    for i in range(1, n_cc + 1):
        dept = departments[(i - 1) % len(departments)]
        cost_centers.append(
            {
                "cost_center_id": f"CC-{i:04d}",
                "cost_center_name": f"{dept['department_name']} {dept['location_id'][-2:]}-{i:02d}",
                "department_id": dept["department_id"],
                "location_id": dept["location_id"],
                "company_id": "RW01",
                "manager_employee_id": None,
            }
        )
    tables["cost_centers"] = pd.DataFrame(cost_centers)

    n_wh = int(profile["n_warehouses"])
    warehouses = []
    for i in range(1, n_wh + 1):
        loc = LOCATIONS[(i - 1) % len(LOCATIONS)]
        warehouses.append(
            {
                "warehouse_id": f"WH-{i:03d}",
                "warehouse_name": f"{loc['city']} Warehouse {i}",
                "location_id": loc["location_id"],
                "capacity_units": int(rng.integers(8000, 25000)),
                "company_id": "RW01",
            }
        )
    tables["warehouses"] = pd.DataFrame(warehouses)

    tables["material_categories"] = pd.DataFrame(
        [
            {
                "category_id": cid,
                "category_name": name,
                "procurement_type": ptype,
            }
            for cid, name, ptype in MATERIAL_CATEGORIES
        ]
    )

    n_emp = int(profile["n_employees"])
    employees = []
    for i in range(1, n_emp + 1):
        dept = departments[(i - 1) % len(departments)]
        employees.append(
            {
                "employee_id": f"EMP-{i:04d}",
                "first_name": FIRST_NAMES[i % len(FIRST_NAMES)],
                "last_name": LAST_NAMES[i % len(LAST_NAMES)],
                "department_id": dept["department_id"],
                "location_id": dept["location_id"],
                "role_title": "Analyst" if i % 5 else "Manager",
                "is_active": True,
            }
        )
    tables["employees"] = pd.DataFrame(employees)
    tables["cost_centers"]["manager_employee_id"] = [
        employees[i % len(employees)]["employee_id"] for i in range(n_cc)
    ]

    n_sup = int(profile["n_suppliers"])
    suppliers = []
    for i in range(1, n_sup + 1):
        reliability = float(np.clip(rng.normal(0.86, 0.10), 0.45, 0.99))
        country = SUPPLIER_COUNTRIES[int(rng.integers(0, len(SUPPLIER_COUNTRIES)))]
        terms = PAYMENT_TERMS[int(rng.integers(0, len(PAYMENT_TERMS)))]
        suppliers.append(
            {
                "supplier_id": f"SUP-{i:04d}",
                "supplier_name": f"Supplier {i:04d} {country}",
                "country_code": country,
                "city": f"City-{country}-{i % 17}",
                "payment_terms_code": terms[0],
                "payment_terms_days": terms[1],
                "currency_code": "EUR" if country in {"DE", "NL", "FR", "BE", "AT", "IT", "ES"} else _choice(rng, CURRENCIES),
                "lead_time_days": int(np.clip(rng.normal(12 + (1 - reliability) * 20, 4), 3, 45)),
                "reliability_score": round(reliability, 4),
                "risk_tier": "High" if reliability < 0.70 else "Medium" if reliability < 0.85 else "Low",
                "procurement_category": PROCUREMENT_CATEGORIES[i % len(PROCUREMENT_CATEGORIES)],
                "is_preferred": reliability >= 0.88,
                "created_at": pd.Timestamp(start_date) - pd.Timedelta(days=int(rng.integers(30, 900))),
            }
        )
    tables["suppliers"] = pd.DataFrame(suppliers)

    contracts = []
    for i, supplier in enumerate(suppliers, start=1):
        if rng.random() < 0.78:
            start = pd.Timestamp(start_date) - pd.Timedelta(days=int(rng.integers(0, 200)))
            end = start + pd.Timedelta(days=int(rng.integers(180, 900)))
            contracts.append(
                {
                    "contract_id": f"CTR-{i:04d}",
                    "supplier_id": supplier["supplier_id"],
                    "contract_start": start.date(),
                    "contract_end": end.date(),
                    "contract_value_eur": round(float(rng.uniform(25000, 850000)), 2),
                    "coverage_pct": round(float(rng.uniform(0.40, 0.95)), 3),
                    "status": "Expired" if end.date() < end_date else "Active",
                    "currency_code": "EUR",
                }
            )
    tables["supplier_contracts"] = pd.DataFrame(contracts)

    n_cus = int(profile["n_customers"])
    customers = []
    for i in range(1, n_cus + 1):
        country = CUSTOMER_COUNTRIES[int(rng.integers(0, len(CUSTOMER_COUNTRIES)))]
        loc = LOCATIONS[i % len(LOCATIONS)]
        terms = PAYMENT_TERMS[int(rng.integers(0, len(PAYMENT_TERMS)))]
        customers.append(
            {
                "customer_id": f"CUS-{i:04d}",
                "customer_name": f"Customer {i:04d} {country}",
                "country_code": country,
                "city": f"City-{country}-{i % 23}",
                "sales_location_id": loc["location_id"],
                "payment_terms_code": terms[0],
                "payment_terms_days": terms[1],
                "segment": _choice(rng, ["Strategic", "Core", "Transactional"], p=[0.15, 0.45, 0.40]),
                "credit_limit_eur": round(float(rng.uniform(10000, 400000)), 2),
                "currency_code": "EUR",
            }
        )
    tables["customers"] = pd.DataFrame(customers)

    n_mat = int(profile["n_materials"])
    materials = []
    for i in range(1, n_mat + 1):
        cat = MATERIAL_CATEGORIES[i % len(MATERIAL_CATEGORIES)]
        unit_cost = float(np.clip(rng.lognormal(3.2, 0.7), 2.5, 1800))
        materials.append(
            {
                "material_id": f"MAT-{i:05d}",
                "material_name": f"{cat[1][:-1] if cat[1].endswith('s') else cat[1]} {i:05d}",
                "category_id": cat[0],
                "base_uom": "EA" if cat[0] != "CAT-CH" else "KG",
                "standard_cost_eur": round(unit_cost, 2),
                "list_price_eur": round(unit_cost * float(rng.uniform(1.25, 1.85)), 2),
                "reorder_point": int(rng.integers(20, 180)),
                "safety_stock": int(rng.integers(10, 80)),
                "lead_time_days": int(rng.integers(5, 28)),
                "abc_class": _choice(rng, ["A", "B", "C"], p=[0.2, 0.3, 0.5]),
                "is_active": True,
            }
        )
    tables["materials"] = pd.DataFrame(materials)

    fx_rows = []
    for day in calendar_days:
        usd = 1.08 + 0.03 * np.sin(day.dayofyear / 18.0) + float(rng.normal(0, 0.004))
        gbp = 0.86 + 0.02 * np.cos(day.dayofyear / 21.0) + float(rng.normal(0, 0.003))
        fx_rows.extend(
            [
                {"rate_date": day.date(), "from_currency": "EUR", "to_currency": "EUR", "rate": 1.0},
                {"rate_date": day.date(), "from_currency": "USD", "to_currency": "EUR", "rate": round(1 / usd, 6)},
                {"rate_date": day.date(), "from_currency": "GBP", "to_currency": "EUR", "rate": round(1 / gbp, 6)},
                {"rate_date": day.date(), "from_currency": "EUR", "to_currency": "USD", "rate": round(usd, 6)},
                {"rate_date": day.date(), "from_currency": "EUR", "to_currency": "GBP", "rate": round(gbp, 6)},
            ]
        )
    tables["currency_rates"] = pd.DataFrame(fx_rows)

    calendar = pd.DataFrame(
        {
            "calendar_date": calendar_days.date,
            "year": calendar_days.year,
            "month": calendar_days.month,
            "quarter": calendar_days.quarter,
            "week": calendar_days.isocalendar().week.astype(int),
            "day_of_week": calendar_days.dayofweek + 1,
            "is_weekend": calendar_days.dayofweek >= 5,
            "is_business_day": calendar_days.dayofweek < 5,
            "fiscal_year": calendar_days.year,
            "fiscal_period": calendar_days.month,
            "seasonal_weight": [_seasonal_weight(ts) for ts in calendar_days],
        }
    )
    tables["calendar"] = calendar

    fx_lookup = tables["currency_rates"]
    fx_lookup = fx_lookup[fx_lookup["to_currency"] == "EUR"][["rate_date", "from_currency", "rate"]]
    fx_map = {(r.rate_date, r.from_currency): r.rate for r in fx_lookup.itertuples(index=False)}

    def to_eur(amount: float, currency: str, on_date: date) -> float:
        rate = fx_map.get((on_date, currency), 1.0 if currency == "EUR" else 0.9)
        return round(float(amount) * float(rate), 2)

    n_po = int(profile["n_purchase_orders"])
    supplier_ids = tables["suppliers"]["supplier_id"].tolist()
    material_ids = tables["materials"]["material_id"].tolist()
    warehouse_ids = tables["warehouses"]["warehouse_id"].tolist()
    employee_ids = tables["employees"]["employee_id"].tolist()
    cost_center_ids = tables["cost_centers"]["cost_center_id"].tolist()
    supplier_meta = tables["suppliers"].set_index("supplier_id").to_dict("index")
    material_meta = tables["materials"].set_index("material_id").to_dict("index")
    warehouse_meta = tables["warehouses"].set_index("warehouse_id").to_dict("index")

    po_dates = _random_dates(rng, business_days, n_po)
    requisitions = []
    purchase_orders = []
    po_items = []
    goods_receipts = []
    invoices = []
    invoice_items = []
    payments = []
    process_events = []
    anomalies = []
    quality_incidents = []
    inventory_movements = []
    gl_entries = []

    event_seq = 1
    gl_seq = 1
    gr_seq = 1
    inv_seq = 1
    pay_seq = 1
    move_seq = 1
    qi_seq = 1

    def add_event(**kwargs: Any) -> None:
        nonlocal event_seq
        process_events.append({"event_id": f"EVT-{event_seq:07d}", **kwargs})
        event_seq += 1

    def add_gl(posting_date, account, debit, credit, cost_center, location, doc_type, doc_id, currency="EUR"):
        nonlocal gl_seq
        gl_entries.append(
            {
                "gl_entry_id": f"GL-{gl_seq:07d}",
                "posting_date": posting_date,
                "document_type": doc_type,
                "document_id": doc_id,
                "account_code": account,
                "account_name": next(name for code, name, *_ in GL_ACCOUNTS if code == account),
                "debit_amount": round(float(debit), 2),
                "credit_amount": round(float(credit), 2),
                "currency_code": currency,
                "amount_eur": round(float(debit or credit), 2),
                "cost_center_id": cost_center,
                "location_id": location,
                "company_id": "RW01",
            }
        )
        gl_seq += 1

    duplicate_invoice_targets = set(rng.choice(np.arange(n_po), size=max(3, n_po // 80), replace=False).tolist())
    missing_gr_targets = set(rng.choice(np.arange(n_po), size=max(3, n_po // 70), replace=False).tolist())
    price_mismatch_targets = set(rng.choice(np.arange(n_po), size=max(4, n_po // 40), replace=False).tolist())
    qty_mismatch_targets = set(rng.choice(np.arange(n_po), size=max(4, n_po // 45), replace=False).tolist())
    late_targets = set(rng.choice(np.arange(n_po), size=max(8, n_po // 8), replace=False).tolist())
    long_approval_targets = set(rng.choice(np.arange(n_po), size=max(4, n_po // 35), replace=False).tolist())
    missing_ts_targets = set(rng.choice(np.arange(n_po), size=max(2, n_po // 120), replace=False).tolist())
    reject_invoice_targets = set(rng.choice(np.arange(n_po), size=max(2, n_po // 90), replace=False).tolist())

    for i in range(n_po):
        po_id = f"PO-{i+1:06d}"
        pr_id = f"PR-{i+1:06d}"
        supplier_id = supplier_ids[int(rng.integers(0, len(supplier_ids)))]
        supplier = supplier_meta[supplier_id]
        warehouse_id = warehouse_ids[int(rng.integers(0, len(warehouse_ids)))]
        location_id = warehouse_meta[warehouse_id]["location_id"]
        requester = employee_ids[int(rng.integers(0, len(employee_ids)))]
        approver = employee_ids[int(rng.integers(0, len(employee_ids)))]
        cost_center_id = cost_center_ids[int(rng.integers(0, len(cost_center_ids)))]
        created = pd.Timestamp(po_dates.iloc[i])
        approval_delay = int(rng.integers(8, 18)) if i in long_approval_targets else int(rng.integers(0, 4))
        approved = created + pd.Timedelta(days=approval_delay)
        po_created = approved + pd.Timedelta(days=int(rng.integers(0, 2)))
        confirmed = po_created + pd.Timedelta(days=int(rng.integers(1, 4)))
        planned_lead = int(supplier["lead_time_days"])
        actual_lead = planned_lead + (int(rng.integers(4, 16)) if i in late_targets else int(rng.integers(-1, 3)))
        actual_lead = max(actual_lead, 1)
        gr_date = confirmed + pd.Timedelta(days=actual_lead)
        invoice_date = gr_date + pd.Timedelta(days=int(rng.integers(0, 6)))
        match_date = invoice_date + pd.Timedelta(days=int(rng.integers(1, 8)))
        invoice_approved = match_date + pd.Timedelta(days=int(rng.integers(0, 4)))
        payment_date = invoice_approved + pd.Timedelta(days=int(supplier["payment_terms_days"]))
        currency = supplier["currency_code"] if rng.random() < 0.12 else "EUR"
        n_lines = int(rng.integers(1, 4))
        po_total = 0.0
        received_total_qty = 0.0
        ordered_total_qty = 0.0

        requisitions.append(
            {
                "requisition_id": pr_id,
                "requester_employee_id": requester,
                "approver_employee_id": approver,
                "location_id": location_id,
                "cost_center_id": cost_center_id,
                "created_at": created,
                "approved_at": approved,
                "status": "Approved",
                "estimated_value_eur": 0.0,
            }
        )

        line_records = []
        for line_no in range(1, n_lines + 1):
            material_id = material_ids[int(rng.integers(0, len(material_ids)))]
            material = material_meta[material_id]
            qty = int(rng.integers(5, 120))
            unit_price = round(float(material["standard_cost_eur"]) * float(rng.uniform(0.95, 1.12)), 2)
            line_amount = round(qty * unit_price, 2)
            po_total += line_amount
            ordered_total_qty += qty
            po_item_id = f"{po_id}-{line_no:02d}"
            item = {
                "po_item_id": po_item_id,
                "purchase_order_id": po_id,
                "line_number": line_no,
                "material_id": material_id,
                "quantity_ordered": qty,
                "unit_price": unit_price,
                "currency_code": currency,
                "line_amount": line_amount,
                "line_amount_eur": to_eur(line_amount, currency, po_created.date()),
            }
            po_items.append(item)
            line_records.append(item)

        amount_eur = to_eur(po_total, currency, po_created.date())
        requisitions[-1]["estimated_value_eur"] = amount_eur
        is_open = payment_date.date() > end_date
        purchase_orders.append(
            {
                "purchase_order_id": po_id,
                "requisition_id": pr_id,
                "supplier_id": supplier_id,
                "warehouse_id": warehouse_id,
                "location_id": location_id,
                "cost_center_id": cost_center_id,
                "buyer_employee_id": requester,
                "order_date": po_created.date(),
                "promised_date": (confirmed + pd.Timedelta(days=planned_lead)).date(),
                "currency_code": currency,
                "order_amount": round(po_total, 2),
                "order_amount_eur": amount_eur,
                "status": "Open" if is_open else "Closed",
                "contract_id": f"CTR-{int(supplier_id.split('-')[1]):04d}" if rng.random() < 0.7 else None,
                "maverick_flag": rng.random() < 0.08,
            }
        )

        add_event(
            case_id=po_id,
            activity="Purchase Requisition Created",
            timestamp=created,
            resource=requester,
            department="Procurement",
            business_location=location_id,
            transaction_value=amount_eur,
            process_type="P2P",
        )
        add_event(
            case_id=po_id,
            activity="Purchase Requisition Approved",
            timestamp=None if i in missing_ts_targets else approved,
            resource=approver,
            department="Procurement",
            business_location=location_id,
            transaction_value=amount_eur,
            process_type="P2P",
        )
        if i in long_approval_targets and rng.random() < 0.5:
            add_event(
                case_id=po_id,
                activity="Purchase Requisition Approved",
                timestamp=approved + pd.Timedelta(days=1),
                resource=approver,
                department="Procurement",
                business_location=location_id,
                transaction_value=amount_eur,
                process_type="P2P",
            )
        add_event(
            case_id=po_id,
            activity="Purchase Order Created",
            timestamp=po_created,
            resource=requester,
            department="Procurement",
            business_location=location_id,
            transaction_value=amount_eur,
            process_type="P2P",
        )
        add_event(
            case_id=po_id,
            activity="Supplier Confirmed",
            timestamp=confirmed,
            resource=supplier_id,
            department="Procurement",
            business_location=location_id,
            transaction_value=amount_eur,
            process_type="P2P",
        )

        missing_gr = i in missing_gr_targets
        if not missing_gr:
            partial = rng.random() < 0.18
            for item in line_records:
                received_qty = item["quantity_ordered"] if not partial else max(1, int(item["quantity_ordered"] * rng.uniform(0.4, 0.8)))
                received_total_qty += received_qty
                gr_id = f"GR-{gr_seq:06d}"
                goods_receipts.append(
                    {
                        "goods_receipt_id": gr_id,
                        "purchase_order_id": po_id,
                        "po_item_id": item["po_item_id"],
                        "material_id": item["material_id"],
                        "warehouse_id": warehouse_id,
                        "quantity_received": received_qty,
                        "receipt_date": gr_date.date(),
                        "posted_at": gr_date,
                    }
                )
                inventory_movements.append(
                    {
                        "movement_id": f"IM-{move_seq:07d}",
                        "material_id": item["material_id"],
                        "warehouse_id": warehouse_id,
                        "movement_type": "Goods Receipt",
                        "quantity": received_qty,
                        "movement_date": gr_date.date(),
                        "reference_document": gr_id,
                        "unit_cost_eur": material_meta[item["material_id"]]["standard_cost_eur"],
                    }
                )
                move_seq += 1
                gr_seq += 1
            add_event(
                case_id=po_id,
                activity="Goods Receipt Posted",
                timestamp=gr_date,
                resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
                department="Warehouse",
                business_location=location_id,
                transaction_value=amount_eur,
                process_type="P2P",
            )
            add_gl(gr_date.date(), "120000", amount_eur, 0, cost_center_id, location_id, "GR", po_id)
            add_gl(gr_date.date(), "200000", 0, amount_eur, cost_center_id, location_id, "GR", po_id)
        else:
            anomalies.append(
                {
                    "anomaly_id": f"AN-GR-{po_id}",
                    "entity_type": "purchase_order",
                    "entity_id": po_id,
                    "anomaly_type": "missing_goods_receipt",
                    "severity": "High",
                    "label": 1,
                }
            )

        invoice_number = f"INV-{supplier_id[-4:]}-{i+1:06d}"
        invoice_id = f"SINV-{inv_seq:06d}"
        price_factor = 1.12 if i in price_mismatch_targets else 1.0
        qty_factor = 1.15 if i in qty_mismatch_targets else 1.0
        invoice_amount = 0.0
        for item in line_records:
            inv_qty = round(item["quantity_ordered"] * qty_factor, 2)
            inv_price = round(item["unit_price"] * price_factor, 2)
            line_amount = round(inv_qty * inv_price, 2)
            invoice_amount += line_amount
            invoice_items.append(
                {
                    "invoice_item_id": f"{invoice_id}-{item['line_number']:02d}",
                    "invoice_id": invoice_id,
                    "po_item_id": item["po_item_id"],
                    "material_id": item["material_id"],
                    "quantity_invoiced": inv_qty,
                    "unit_price": inv_price,
                    "line_amount": line_amount,
                    "currency_code": currency,
                }
            )
        invoice_amount_eur = to_eur(invoice_amount, currency, invoice_date.date())
        vat_rate = 0.19 if location_id.startswith("LOC-") and location_id in {"LOC-MA", "LOC-WD", "LOC-ST", "LOC-KA"} else 0.20
        status = "Rejected" if i in reject_invoice_targets else "Posted"
        invoices.append(
            {
                "invoice_id": invoice_id,
                "invoice_number": invoice_number,
                "supplier_id": supplier_id,
                "purchase_order_id": po_id,
                "invoice_date": invoice_date.date(),
                "received_at": invoice_date,
                "currency_code": currency,
                "net_amount": round(invoice_amount, 2),
                "vat_rate": vat_rate,
                "vat_amount": round(invoice_amount * vat_rate, 2),
                "gross_amount": round(invoice_amount * (1 + vat_rate), 2),
                "net_amount_eur": invoice_amount_eur,
                "payment_terms_code": supplier["payment_terms_code"],
                "status": status,
                "due_date": (invoice_date + pd.Timedelta(days=int(supplier["payment_terms_days"]))).date(),
            }
        )
        add_event(
            case_id=po_id,
            activity="Supplier Invoice Received",
            timestamp=invoice_date if not (missing_gr and rng.random() < 0.4) else invoice_date - pd.Timedelta(days=actual_lead + 2),
            resource=supplier_id,
            department="Finance",
            business_location=location_id,
            transaction_value=invoice_amount_eur,
            process_type="P2P",
        )
        add_event(
            case_id=po_id,
            activity="Three-Way Match Completed",
            timestamp=match_date,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Finance",
            business_location=location_id,
            transaction_value=invoice_amount_eur,
            process_type="P2P",
        )
        add_event(
            case_id=po_id,
            activity="Invoice Approved",
            timestamp=invoice_approved,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Finance",
            business_location=location_id,
            transaction_value=invoice_amount_eur,
            process_type="P2P",
        )

        if i in duplicate_invoice_targets:
            dup_id = f"SINV-{inv_seq:06d}-DUP"
            invoices.append({**invoices[-1], "invoice_id": dup_id, "status": "Posted"})
            anomalies.append(
                {
                    "anomaly_id": f"AN-DUP-{po_id}",
                    "entity_type": "supplier_invoice",
                    "entity_id": dup_id,
                    "anomaly_type": "duplicate_invoice",
                    "severity": "High",
                    "label": 1,
                }
            )
        if i in price_mismatch_targets:
            anomalies.append(
                {
                    "anomaly_id": f"AN-PRC-{po_id}",
                    "entity_type": "supplier_invoice",
                    "entity_id": invoice_id,
                    "anomaly_type": "price_mismatch",
                    "severity": "Medium",
                    "label": 1,
                }
            )
        if i in qty_mismatch_targets:
            anomalies.append(
                {
                    "anomaly_id": f"AN-QTY-{po_id}",
                    "entity_type": "supplier_invoice",
                    "entity_id": invoice_id,
                    "anomaly_type": "quantity_mismatch",
                    "severity": "Medium",
                    "label": 1,
                }
            )
        if i in late_targets:
            anomalies.append(
                {
                    "anomaly_id": f"AN-LATE-{po_id}",
                    "entity_type": "purchase_order",
                    "entity_id": po_id,
                    "anomaly_type": "late_delivery",
                    "severity": "Medium",
                    "label": 1,
                }
            )
        if i in long_approval_targets:
            anomalies.append(
                {
                    "anomaly_id": f"AN-APR-{po_id}",
                    "entity_type": "purchase_requisition",
                    "entity_id": pr_id,
                    "anomaly_type": "long_approval",
                    "severity": "Low",
                    "label": 1,
                }
            )

        if status != "Rejected" and payment_date.date() <= end_date:
            payments.append(
                {
                    "payment_id": f"SPAY-{pay_seq:06d}",
                    "invoice_id": invoice_id,
                    "supplier_id": supplier_id,
                    "payment_date": payment_date.date(),
                    "amount": round(invoice_amount * (1 + vat_rate), 2),
                    "currency_code": currency,
                    "amount_eur": to_eur(invoice_amount * (1 + vat_rate), currency, payment_date.date()),
                    "payment_method": "SEPA",
                }
            )
            add_event(
                case_id=po_id,
                activity="Supplier Payment Posted",
                timestamp=payment_date,
                resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
                department="Finance",
                business_location=location_id,
                transaction_value=invoice_amount_eur,
                process_type="P2P",
            )
            add_gl(payment_date.date(), "200000", invoice_amount_eur, 0, cost_center_id, location_id, "PAY", invoice_id)
            add_gl(payment_date.date(), "100000", 0, invoice_amount_eur, cost_center_id, location_id, "PAY", invoice_id)
            pay_seq += 1
        elif status != "Rejected":
            add_gl(invoice_date.date(), "610000", invoice_amount_eur, 0, cost_center_id, location_id, "INV", invoice_id)
            add_gl(invoice_date.date(), "200000", 0, invoice_amount_eur, cost_center_id, location_id, "INV", invoice_id)

        if rng.random() < (1 - float(supplier["reliability_score"])) * 0.35:
            quality_incidents.append(
                {
                    "incident_id": f"QI-{qi_seq:05d}",
                    "supplier_id": supplier_id,
                    "material_id": line_records[0]["material_id"],
                    "purchase_order_id": po_id,
                    "incident_date": gr_date.date() if not missing_gr else invoice_date.date(),
                    "severity": _choice(rng, ["Low", "Medium", "High"], p=[0.5, 0.35, 0.15]),
                    "defect_qty": int(rng.integers(1, 12)),
                    "status": "Closed" if rng.random() < 0.7 else "Open",
                }
            )
            qi_seq += 1

        inv_seq += 1

    # Inject a few missing master-data supplier references after generation for quality tests.
    if invoices:
        invoices[0]["supplier_id"] = invoices[0]["supplier_id"]
        broken = dict(invoices[min(3, len(invoices) - 1)])
        broken["invoice_id"] = "SINV-BROKEN-001"
        broken["supplier_id"] = "SUP-MISSING"
        broken["invoice_number"] = "INV-BROKEN-001"
        invoices.append(broken)
        anomalies.append(
            {
                "anomaly_id": "AN-MD-001",
                "entity_type": "supplier_invoice",
                "entity_id": "SINV-BROKEN-001",
                "anomaly_type": "missing_master_data",
                "severity": "High",
                "label": 1,
            }
        )

    tables["purchase_requisitions"] = pd.DataFrame(requisitions)
    tables["purchase_orders"] = pd.DataFrame(purchase_orders)
    tables["purchase_order_items"] = pd.DataFrame(po_items)
    tables["goods_receipts"] = pd.DataFrame(goods_receipts)
    tables["supplier_invoices"] = pd.DataFrame(invoices)
    tables["supplier_invoice_items"] = pd.DataFrame(invoice_items)
    tables["supplier_payments"] = pd.DataFrame(payments)
    tables["quality_incidents"] = pd.DataFrame(quality_incidents)

    # Order to cash
    n_so = int(profile["n_sales_orders"])
    customer_ids = tables["customers"]["customer_id"].tolist()
    customer_meta = tables["customers"].set_index("customer_id").to_dict("index")
    so_dates = _random_dates(rng, business_days, n_so)
    sales_orders = []
    so_items = []
    shipments = []
    customer_invoices = []
    customer_payments = []
    ship_seq = 1
    cinv_seq = 1
    cpay_seq = 1

    for i in range(n_so):
        so_id = f"SO-{i+1:06d}"
        customer_id = customer_ids[int(rng.integers(0, len(customer_ids)))]
        customer = customer_meta[customer_id]
        location_id = customer["sales_location_id"]
        warehouse_id = warehouse_ids[int(rng.integers(0, len(warehouse_ids)))]
        created = pd.Timestamp(so_dates.iloc[i])
        confirmed = created + pd.Timedelta(days=int(rng.integers(0, 2)))
        availability = confirmed + pd.Timedelta(days=int(rng.integers(0, 2)))
        ship_date = availability + pd.Timedelta(days=int(rng.integers(1, 8)))
        invoice_date = ship_date + pd.Timedelta(days=int(rng.integers(0, 2)))
        pay_delay = int(customer["payment_terms_days"]) + (int(rng.integers(5, 25)) if rng.random() < 0.18 else int(rng.integers(-2, 4)))
        payment_date = invoice_date + pd.Timedelta(days=max(pay_delay, 1))
        cancelled = rng.random() < 0.03
        returned = (not cancelled) and rng.random() < 0.04
        n_lines = int(rng.integers(1, 4))
        order_total = 0.0
        cogs_total = 0.0
        for line_no in range(1, n_lines + 1):
            material_id = material_ids[int(rng.integers(0, len(material_ids)))]
            material = material_meta[material_id]
            qty = int(rng.integers(1, 40))
            price = float(material["list_price_eur"])
            line_amount = round(qty * price, 2)
            order_total += line_amount
            cogs_total += round(qty * float(material["standard_cost_eur"]), 2)
            so_items.append(
                {
                    "so_item_id": f"{so_id}-{line_no:02d}",
                    "sales_order_id": so_id,
                    "line_number": line_no,
                    "material_id": material_id,
                    "quantity_ordered": qty,
                    "unit_price_eur": price,
                    "line_amount_eur": line_amount,
                }
            )
            if not cancelled:
                ship_qty = qty if rng.random() > 0.12 else max(1, int(qty * rng.uniform(0.5, 0.9)))
                shipments.append(
                    {
                        "shipment_id": f"SH-{ship_seq:06d}",
                        "sales_order_id": so_id,
                        "so_item_id": f"{so_id}-{line_no:02d}",
                        "material_id": material_id,
                        "warehouse_id": warehouse_id,
                        "quantity_shipped": ship_qty,
                        "ship_date": ship_date.date(),
                    }
                )
                inventory_movements.append(
                    {
                        "movement_id": f"IM-{move_seq:07d}",
                        "material_id": material_id,
                        "warehouse_id": warehouse_id,
                        "movement_type": "Goods Issue",
                        "quantity": -ship_qty,
                        "movement_date": ship_date.date(),
                        "reference_document": so_id,
                        "unit_cost_eur": material["standard_cost_eur"],
                    }
                )
                move_seq += 1
                ship_seq += 1
        status = "Cancelled" if cancelled else "Returned" if returned else "Closed" if payment_date.date() <= end_date else "Open"
        sales_orders.append(
            {
                "sales_order_id": so_id,
                "customer_id": customer_id,
                "location_id": location_id,
                "warehouse_id": warehouse_id,
                "order_date": created.date(),
                "promised_date": (created + pd.Timedelta(days=10)).date(),
                "currency_code": "EUR",
                "order_amount_eur": round(order_total, 2),
                "status": status,
            }
        )
        add_event(
            case_id=so_id,
            activity="Sales Order Created",
            timestamp=created,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Sales",
            business_location=location_id,
            transaction_value=order_total,
            process_type="O2C",
        )
        if cancelled:
            continue
        add_event(
            case_id=so_id,
            activity="Sales Order Confirmed",
            timestamp=confirmed,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Sales",
            business_location=location_id,
            transaction_value=order_total,
            process_type="O2C",
        )
        add_event(
            case_id=so_id,
            activity="Inventory Availability Checked",
            timestamp=availability,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Warehouse",
            business_location=location_id,
            transaction_value=order_total,
            process_type="O2C",
        )
        add_event(
            case_id=so_id,
            activity="Goods Shipped",
            timestamp=ship_date,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Logistics",
            business_location=location_id,
            transaction_value=order_total,
            process_type="O2C",
        )
        vat_rate = 0.19
        customer_invoices.append(
            {
                "customer_invoice_id": f"CINV-{cinv_seq:06d}",
                "sales_order_id": so_id,
                "customer_id": customer_id,
                "invoice_date": invoice_date.date(),
                "due_date": (invoice_date + pd.Timedelta(days=int(customer["payment_terms_days"]))).date(),
                "net_amount_eur": round(order_total, 2),
                "vat_rate": vat_rate,
                "vat_amount_eur": round(order_total * vat_rate, 2),
                "gross_amount_eur": round(order_total * (1 + vat_rate), 2),
                "status": "Paid" if payment_date.date() <= end_date else "Open",
                "location_id": location_id,
            }
        )
        add_event(
            case_id=so_id,
            activity="Customer Invoice Posted",
            timestamp=invoice_date,
            resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
            department="Finance",
            business_location=location_id,
            transaction_value=order_total,
            process_type="O2C",
        )
        add_gl(invoice_date.date(), "110000", order_total, 0, cost_center_ids[0], location_id, "CINV", so_id)
        add_gl(invoice_date.date(), "400000", 0, order_total, cost_center_ids[0], location_id, "CINV", so_id)
        add_gl(invoice_date.date(), "500000", cogs_total, 0, cost_center_ids[0], location_id, "COGS", so_id)
        add_gl(invoice_date.date(), "120000", 0, cogs_total, cost_center_ids[0], location_id, "COGS", so_id)
        if payment_date.date() <= end_date:
            customer_payments.append(
                {
                    "customer_payment_id": f"CPAY-{cpay_seq:06d}",
                    "customer_invoice_id": f"CINV-{cinv_seq:06d}",
                    "customer_id": customer_id,
                    "payment_date": payment_date.date(),
                    "amount_eur": round(order_total * (1 + vat_rate), 2),
                    "days_late": max((payment_date.date() - (invoice_date + pd.Timedelta(days=int(customer["payment_terms_days"]))).date()).days, 0),
                }
            )
            add_event(
                case_id=so_id,
                activity="Customer Payment Received",
                timestamp=payment_date,
                resource=customer_id,
                department="Finance",
                business_location=location_id,
                transaction_value=order_total,
                process_type="O2C",
            )
            add_gl(payment_date.date(), "100000", order_total, 0, cost_center_ids[0], location_id, "CPAY", so_id)
            add_gl(payment_date.date(), "110000", 0, order_total, cost_center_ids[0], location_id, "CPAY", so_id)
            cpay_seq += 1
        if returned:
            add_event(
                case_id=so_id,
                activity="Goods Shipped",
                timestamp=ship_date + pd.Timedelta(days=6),
                resource=employee_ids[int(rng.integers(0, len(employee_ids)))],
                department="Logistics",
                business_location=location_id,
                transaction_value=order_total,
                process_type="O2C",
            )
        cinv_seq += 1

    tables["sales_orders"] = pd.DataFrame(sales_orders)
    tables["sales_order_items"] = pd.DataFrame(so_items)
    tables["shipments"] = pd.DataFrame(shipments)
    tables["customer_invoices"] = pd.DataFrame(customer_invoices)
    tables["customer_payments"] = pd.DataFrame(customer_payments)

    extra_moves = int(profile["n_inventory_movements_extra"])
    for _ in range(extra_moves):
        material_id = material_ids[int(rng.integers(0, len(material_ids)))]
        warehouse_id = warehouse_ids[int(rng.integers(0, len(warehouse_ids)))]
        mtype = _choice(rng, ["Transfer In", "Transfer Out", "Adjustment", "Goods Issue"], p=[0.25, 0.25, 0.15, 0.35])
        qty = int(rng.integers(1, 40))
        if mtype in {"Transfer Out", "Goods Issue"}:
            qty = -qty
        if mtype == "Adjustment" and rng.random() < 0.08:
            qty = int(rng.integers(200, 500))
            anomalies.append(
                {
                    "anomaly_id": f"AN-STK-{move_seq:07d}",
                    "entity_type": "inventory_movement",
                    "entity_id": f"IM-{move_seq:07d}",
                    "anomaly_type": "unexpected_stock_movement",
                    "severity": "Medium",
                    "label": 1,
                }
            )
        move_date = pd.Timestamp(_choice(rng, business_days)).date()
        inventory_movements.append(
            {
                "movement_id": f"IM-{move_seq:07d}",
                "material_id": material_id,
                "warehouse_id": warehouse_id,
                "movement_type": mtype,
                "quantity": qty,
                "movement_date": move_date,
                "reference_document": f"ADJ-{move_seq:07d}",
                "unit_cost_eur": material_meta[material_id]["standard_cost_eur"],
            }
        )
        move_seq += 1

    tables["inventory_movements"] = pd.DataFrame(inventory_movements)
    moves = tables["inventory_movements"].copy()
    moves["signed_value"] = moves["quantity"] * moves["unit_cost_eur"]
    snapshot_dates = pd.date_range(start_date, end_date, freq="ME")
    snapshots = []
    # Build month-end snapshots from cumulative movements up to each month.
    moves["movement_date"] = pd.to_datetime(moves["movement_date"])
    for snap_date in snapshot_dates:
        subset = moves[moves["movement_date"] <= snap_date]
        grouped = subset.groupby(["material_id", "warehouse_id"], as_index=False).agg(
            on_hand_qty=("quantity", "sum"),
            unit_cost_eur=("unit_cost_eur", "mean"),
        )
        grouped["snapshot_date"] = snap_date.date()
        grouped["inventory_value_eur"] = (grouped["on_hand_qty"] * grouped["unit_cost_eur"]).round(2)
        snapshots.append(grouped)
    tables["inventory_snapshots"] = pd.concat(snapshots, ignore_index=True) if snapshots else pd.DataFrame()

    # Budgets and extra operating expenses to complete R2R.
    budgets = []
    months = pd.period_range(start=start_date, end=end_date, freq="M")
    for month in months:
        for cc in cost_center_ids:
            budgets.append(
                {
                    "budget_id": f"BDG-{month.strftime('%Y%m')}-{cc}",
                    "fiscal_year": month.year,
                    "fiscal_period": month.month,
                    "cost_center_id": cc,
                    "account_code": "600000",
                    "budget_amount_eur": round(float(rng.uniform(8000, 45000)), 2),
                    "currency_code": "EUR",
                }
            )
            actual = round(float(rng.uniform(6000, 52000)), 2)
            posting = date(month.year, month.month, 15)
            loc = tables["cost_centers"].set_index("cost_center_id").loc[cc, "location_id"]
            add_gl(posting, "600000", actual, 0, cc, loc, "OPEX", f"OPEX-{month.strftime('%Y%m')}-{cc}")
            add_gl(posting, "100000", 0, actual, cc, loc, "OPEX", f"OPEX-{month.strftime('%Y%m')}-{cc}")
    tables["budgets"] = pd.DataFrame(budgets)
    tables["general_ledger_entries"] = pd.DataFrame(gl_entries)
    tables["process_events"] = pd.DataFrame(process_events)
    tables["anomaly_labels"] = pd.DataFrame(anomalies)

    # Inject a small number of inconsistent currency values for quality detection.
    if not tables["purchase_orders"].empty:
        idx = tables["purchase_orders"].index[0]
        tables["purchase_orders"].loc[idx, "currency_code"] = "XXX"
        anomalies.append(
            {
                "anomaly_id": "AN-CUR-001",
                "entity_type": "purchase_order",
                "entity_id": tables["purchase_orders"].loc[idx, "purchase_order_id"],
                "anomaly_type": "inconsistent_currency",
                "severity": "Medium",
                "label": 1,
            }
        )
        tables["anomaly_labels"] = pd.DataFrame(anomalies)

    logger.info(
        "Generated tables: %s",
        {name: len(df) for name, df in tables.items()},
    )
    return tables


def persist_raw_dataset(tables: dict[str, pd.DataFrame], profile_name: str) -> dict[str, Any]:
    settings = get_settings()
    raw_dir = settings.resolve(settings.raw_dir) / profile_name
    raw_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "profile": profile_name,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "seed": settings.seed,
        "tables": {},
    }
    for name, df in tables.items():
        csv_path = raw_dir / f"{name}.csv"
        parquet_path = raw_dir / f"{name}.parquet"
        df.to_csv(csv_path, index=False)
        df.to_parquet(parquet_path, index=False)
        checksum = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        manifest["tables"][name] = {
            "rows": int(len(df)),
            "csv": str(csv_path),
            "parquet": str(parquet_path),
            "checksum": checksum,
        }
    manifest_path = raw_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    labels = tables.get("anomaly_labels")
    if labels is not None:
        eval_dir = settings.resolve(settings.evaluation_dir)
        eval_dir.mkdir(parents=True, exist_ok=True)
        labels.to_parquet(eval_dir / "anomaly_labels.parquet", index=False)
        labels.to_csv(eval_dir / "anomaly_labels.csv", index=False)
    logger.info("Persisted raw dataset to %s", raw_dir)
    return manifest
