"""Streamlit page renderers. Business logic stays in the service layer."""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import streamlit as st

from enterpriseiq.analytics import finance, inventory, procurement, sales, suppliers
from enterpriseiq.database.connection import query_df
from enterpriseiq.ui.layout import (
    apply_theme,
    download_csv,
    empty_state,
    get_service,
    kpi_card,
    render_header,
    render_sidebar_filters,
)


def _setup(title: str, subtitle: str):
    apply_theme()
    service = get_service()
    filters = render_sidebar_filters(service)
    render_header(title, subtitle)
    return service, filters


def page_executive() -> None:
    service, filters = _setup(
        "Executive Control Tower",
        "Governed enterprise KPIs for RheinWorks Industrial Group. Synthetic demonstration data.",
    )
    kpis = service.kpis(filters["location_id"], filters["date_from"], filters["date_to"])
    cols = st.columns(4)
    cards = [
        ("Total revenue", f"EUR {kpis['total_revenue']:,.0f}", "Non-cancelled sales"),
        ("Procurement spend", f"EUR {kpis['procurement_spend']:,.0f}", "PO item value"),
        ("Gross profit", f"EUR {kpis['gross_profit']:,.0f}", "Revenue minus standard cost"),
        ("Gross margin", f"{kpis['gross_margin']:.1%}", "Gross profit / revenue"),
        ("Inventory value", f"EUR {kpis['inventory_value']:,.0f}", "Current movement-derived stock"),
        ("Open purchase orders", f"{kpis['open_purchase_orders']:,}", "Status = Open"),
        ("Supplier OTD", f"{kpis['supplier_otd']:.1%}", "On-time receipts"),
        ("Data quality score", f"{kpis['data_quality_score']:.1%}", "Weighted quality dimensions"),
    ]
    for idx, card in enumerate(cards):
        with cols[idx % 4]:
            kpi_card(*card)
    st.markdown("### Executive alerts")
    if kpis["overdue_invoices"] > 0:
        st.markdown(
            f"<div class='eiq-alert'>{kpis['overdue_invoices']} supplier invoices are overdue and unpaid.</div>",
            unsafe_allow_html=True,
        )
    if kpis["supplier_otd"] < 0.85:
        st.markdown("<div class='eiq-alert'>Supplier on-time delivery is below 85%.</div>", unsafe_allow_html=True)
    monthly = finance.monthly_trends()
    region = sales.revenue_by_region()
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(px.line(monthly, x="month", y="revenue", title="Monthly revenue"), use_container_width=True)
    with c2:
        st.plotly_chart(px.bar(region, x="location_name", y="revenue", color="region", title="Revenue by location"), use_container_width=True)
    budget = finance.budget_variance().groupby(["fiscal_year", "fiscal_period"], as_index=False)[["budget_eur", "actual_eur"]].sum()
    st.plotly_chart(px.bar(budget, x="fiscal_period", y=["budget_eur", "actual_eur"], barmode="group", title="Budget versus actual operating expense"), use_container_width=True)
    download_csv(pd.DataFrame([kpis]), "executive_kpis.csv")
    st.caption(f"Last refresh: {kpis.get('refresh_timestamp')}")


def page_procurement() -> None:
    _setup("Procurement Analytics", "Spend, lifecycle, contract coverage, and purchasing bottlenecks.")
    summary = procurement.spend_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spend", f"EUR {summary['spend_eur']:,.0f}")
    c2.metric("Purchase orders", f"{int(summary['purchase_orders']):,}")
    c3.metric("Avg lead time (days)", f"{summary['avg_cycle_days']:.1f}")
    c4.metric("Contract coverage", f"{summary['contract_coverage']:.1%}")
    cat = procurement.spend_by_category()
    loc = procurement.spend_by_location()
    pareto = procurement.pareto_spend()
    a, b = st.columns(2)
    a.plotly_chart(px.bar(cat, x="category_name", y="spend_eur", title="Spend by category"), use_container_width=True)
    b.plotly_chart(px.bar(loc, x="location_name", y="spend_eur", title="Spend by location"), use_container_width=True)
    st.plotly_chart(px.line(pareto.head(30), x="supplier_name", y="cum_share", title="Spend concentration / Pareto"), use_container_width=True)
    st.subheader("Purchase price variance")
    st.dataframe(procurement.price_variance(), use_container_width=True)
    st.subheader("Purchase orders")
    status = st.selectbox("Status filter", ["All", "Open", "Closed"])
    orders = procurement.purchase_orders(None if status == "All" else status, limit=100)
    st.dataframe(orders, use_container_width=True)
    download_csv(orders, "purchase_orders.csv")
    st.metric("Open order value", f"EUR {procurement.open_order_value():,.0f}")
    st.metric("Maverick / off-contract indicator", f"{summary['maverick_rate']:.1%}")


def page_suppliers() -> None:
    _setup("Supplier Intelligence", "Scorecards, concentration, contract expiry, and explainable risk indicators.")
    cards = suppliers.supplier_scorecards()
    st.dataframe(cards, use_container_width=True)
    download_csv(cards, "supplier_scorecards.csv")
    conc = suppliers.concentration()
    st.plotly_chart(px.bar(conc.head(15), x="supplier_id", y="share", title="Supplier spend concentration"), use_container_width=True)
    expiry = suppliers.contract_expiry(180)
    st.subheader("Contract expiry monitoring")
    if expiry.empty:
        empty_state("No contracts expire in the selected horizon.")
    else:
        st.dataframe(expiry, use_container_width=True)
    supplier_id = st.selectbox("Supplier detail", cards["supplier_id"].tolist())
    detail = suppliers.supplier_detail(supplier_id)
    risk = suppliers.risk_explanation(supplier_id)
    st.json({"detail": detail["master"], "risk": risk})
    st.caption(risk.get("disclaimer", ""))


def page_finance() -> None:
    _setup("Financial Analytics", "Revenue, margin, aging, budget variance, and reconciliation checks.")
    summary = finance.finance_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revenue", f"EUR {summary['revenue']:,.0f}")
    c2.metric("Gross profit", f"EUR {summary['gp']:,.0f}")
    c3.metric("Gross margin", f"{summary['gross_margin']:.1%}")
    c4.metric("Revenue vs GL delta", f"EUR {summary['revenue_reconciliation_delta']:,.2f}")
    st.caption("A non-zero reconciliation delta can occur because cancelled orders are excluded from sales facts while GL postings follow invoice events.")
    monthly = finance.monthly_trends()
    st.plotly_chart(px.line(monthly, x="month", y=["revenue", "gross_profit"], title="Monthly financial trend"), use_container_width=True)
    variance = finance.budget_variance()
    waterfall = variance.groupby("fiscal_period", as_index=False)["variance_eur"].sum()
    st.plotly_chart(px.bar(waterfall, x="fiscal_period", y="variance_eur", title="Budget variance by period"), use_container_width=True)
    a, b = st.columns(2)
    a.subheader("Accounts payable aging")
    a.dataframe(finance.ap_aging().head(50), use_container_width=True)
    b.subheader("Accounts receivable aging")
    b.dataframe(finance.ar_aging().head(50), use_container_width=True)
    st.subheader("Cost center performance")
    st.dataframe(finance.cost_center_performance(), use_container_width=True)


def page_sales() -> None:
    _setup("Sales Analytics", "Revenue, fulfillment, customer profitability, and late payments.")
    summary = sales.sales_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revenue", f"EUR {summary['revenue']:,.0f}")
    c2.metric("Orders", f"{int(summary['orders']):,}")
    c3.metric("Average order value", f"EUR {summary['average_order_value']:,.0f}")
    c4.metric("Fulfillment rate", f"{summary['fulfillment_rate']:.1%}")
    st.plotly_chart(px.line(sales.monthly_sales(), x="month", y="revenue", title="Sales trend"), use_container_width=True)
    a, b = st.columns(2)
    a.dataframe(sales.revenue_by_customer(), use_container_width=True)
    b.dataframe(sales.revenue_by_product(), use_container_width=True)
    st.subheader("Late payments")
    st.dataframe(sales.late_payments(), use_container_width=True)


def page_inventory() -> None:
    _setup("Inventory Intelligence", "Current stock, valuation, ABC, aging, and reorder recommendations.")
    summary = inventory.inventory_summary()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Inventory value", f"EUR {summary['inventory_value']:,.0f}")
    c2.metric("On-hand quantity", f"{summary['on_hand_qty']:,.0f}")
    c3.metric("Turnover", f"{summary['inventory_turnover']:.2f}")
    dio = summary["days_inventory_outstanding"]
    c4.metric("Days inventory outstanding", "n/a" if dio is None else f"{dio:.1f}")
    st.caption("Current inventory balances are derived from movements and are not the sum of historical snapshots.")
    stock = inventory.stockout_and_overstock()
    st.dataframe(stock.head(200), use_container_width=True)
    download_csv(stock, "inventory_current.csv")
    a, b = st.columns(2)
    a.plotly_chart(px.bar(inventory.abc_analysis().head(30), x="material_id", y="movement_value", color="abc_class", title="ABC analysis"), use_container_width=True)
    b.dataframe(inventory.warehouse_utilization(), use_container_width=True)
    st.subheader("Inventory aging")
    st.dataframe(inventory.aging().head(50), use_container_width=True)


def page_process_mining() -> None:
    _setup("Business Process Mining", "P2P and O2C event-log analysis, variants, bottlenecks, and conformance deviations.")
    process_type = st.radio("Process", ["P2P", "O2C"], horizontal=True)
    variants = query_df(f"SELECT * FROM gold.{process_type.lower()}_variants ORDER BY case_count DESC")
    bottlenecks = query_df(f"SELECT * FROM gold.{process_type.lower()}_bottlenecks ORDER BY bottleneck_score DESC")
    dfg = query_df(f"SELECT * FROM gold.{process_type.lower()}_dfg ORDER BY frequency DESC")
    deviations = query_df(f"SELECT * FROM gold.{process_type.lower()}_deviations")
    perf = query_df(f"SELECT * FROM gold.{process_type.lower()}_performance")
    loc = query_df("SELECT * FROM gold.process_location_performance WHERE process_type = ?", [process_type])
    c1, c2, c3 = st.columns(3)
    c1.metric("Cases", f"{perf['case_id'].nunique() if not perf.empty else 0}")
    c2.metric("Avg throughput (days)", f"{perf['throughput_days'].mean():.1f}" if not perf.empty else "n/a")
    c3.metric("SLA violation rate", f"{perf['sla_violation'].mean():.1%}" if not perf.empty else "n/a")
    st.subheader("Directly-follows graph")
    st.dataframe(dfg, use_container_width=True)
    if not dfg.empty:
        st.plotly_chart(px.bar(dfg.head(15), x="source", y="frequency", color="target", title="Activity transitions"), use_container_width=True)
    st.subheader("Process variants")
    st.dataframe(variants.head(20), use_container_width=True)
    st.subheader("Bottlenecks")
    st.dataframe(bottlenecks.head(15), use_container_width=True)
    st.subheader("Deviations")
    if deviations.empty:
        empty_state("No deviations detected.")
    else:
        st.dataframe(deviations["deviation"].value_counts().rename_axis("deviation").reset_index(name="cases"), use_container_width=True)
    st.subheader("Location comparison")
    st.dataframe(loc, use_container_width=True)
    st.markdown(
        """
        **Reference P2P path:** Requisition Created → Requisition Approved → PO Created → Supplier Confirmed → Goods Receipt → Invoice Received → Three-Way Match → Invoice Approved → Payment
        **Reference O2C path:** Order Created → Order Confirmed → Availability Check → Goods Shipped → Customer Invoice → Customer Payment
        """
    )


def page_ai_risk() -> None:
    _setup("AI Risk and Anomaly Center", "Decision-support alerts for invoices, suppliers, inventory, and finance. Not confirmed fraud findings.")
    st.markdown("<div class='eiq-note'>Alerts are analytical review indicators. They do not confirm fraud or misconduct.</div>", unsafe_allow_html=True)
    matches = query_df("SELECT * FROM gold.invoice_match_results WHERE status <> 'Matched'")
    st.subheader("Invoices requiring review")
    st.dataframe(matches.head(100), use_container_width=True)
    anomalies = query_df("SELECT * FROM ml.invoice_anomaly_scores ORDER BY anomaly_score DESC LIMIT 50")
    st.subheader("Invoice anomaly scores")
    st.dataframe(anomalies, use_container_width=True)
    cards = suppliers.supplier_scorecards().sort_values("on_time_delivery_rate").head(10)
    st.subheader("Supplier delivery risks")
    st.dataframe(cards, use_container_width=True)
    stock = inventory.stockout_and_overstock()
    st.subheader("Inventory anomalies")
    st.dataframe(stock[(stock["stockout_flag"]) | (stock["overstock_flag"])].head(50), use_container_width=True)
    metrics = query_df("SELECT model_id, metrics_json, trained_at FROM ml.model_registry")
    st.subheader("Model metrics from actual evaluation")
    for _, row in metrics.iterrows():
        st.markdown(f"**{row['model_id']}** · trained {row['trained_at']}")
        st.json(json.loads(row["metrics_json"]))


def page_governance() -> None:
    service, _ = _setup("Data Governance Center", "Quality results, quarantine, lineage, contracts, and the data product catalog.")
    quality = service.data_quality()
    st.subheader("Data quality results")
    st.dataframe(quality, use_container_width=True)
    failed = quality[quality["status"] == "FAIL"]
    if not failed.empty:
        st.warning(f"{len(failed)} quality rules failed. Invalid records are quarantined rather than silently deleted.")
    quarantine = query_df("SELECT * FROM quality.quarantine")
    st.subheader("Quarantined records")
    st.dataframe(quarantine.head(100), use_container_width=True)
    search = st.text_input("Search data products")
    products = service.data_products(search or None)
    st.subheader("Data product catalog")
    st.dataframe(products, use_container_width=True)
    st.subheader("Lineage")
    st.dataframe(query_df("SELECT * FROM governance.lineage"), use_container_width=True)
    runs = query_df("SELECT * FROM meta.pipeline_runs ORDER BY finished_at DESC")
    st.subheader("Pipeline execution status")
    st.dataframe(runs, use_container_width=True)
    freshness = query_df("SELECT MAX(finished_at) AS last_success FROM meta.pipeline_runs WHERE status = 'SUCCESS'")
    st.caption(f"Data freshness: {freshness.iloc[0]['last_success']}")


def page_assistant() -> None:
    service, _ = _setup("Intelligent Business Assistant", "Rule-based analytical assistant over approved metrics. This is not a large language model.")
    question = st.text_input("Ask a business question", "What was our procurement spend last month?")
    if st.button("Ask") or question:
        try:
            result = service.assistant(question)
            st.success(result["answer"])
            st.write("Metric definition:", result["metric_definition"])
            st.write("Data source:", result["data_source"])
            st.write("Dashboard:", result["dashboard"])
            st.write("Last refresh:", result.get("refresh_timestamp"))
            st.write("Filters:", result.get("filters"))
            values = result.get("values")
            if isinstance(values, list):
                st.dataframe(pd.DataFrame(values), use_container_width=True)
            else:
                st.json(values)
        except Exception as exc:
            st.error(str(exc))


def page_system() -> None:
    _setup("System Information", "Architecture, SAP conceptual alignment, limitations, and author notes.")
    st.markdown(
        """
        **EnterpriseIQ** is an educational enterprise analytics platform for the synthetic company RheinWorks Industrial Group.

        ### Business scenario
        RheinWorks operates in Mannheim, Walldorf, Stuttgart, Karlsruhe, Rotterdam, and Lyon. The platform consolidates procurement, sales, inventory, finance, supplier, and process data.

        ### Technical architecture
        Synthetic ERP generation → Bronze Parquet → Silver validation and quarantine → Gold star schemas → KPI services → Streamlit and FastAPI.

        ### Implemented technologies
        Python, SQL, DuckDB, Parquet, Pandas, dbt Core, FastAPI, Streamlit, Plotly, scikit-learn, PM4Py, Pandera, Pytest.

        ### SAP conceptual alignment
        SAP names are used only as architectural inspiration. This project does not claim affiliation, endorsement, or certification by SAP.
        Simulated OData endpoints, if used, are labeled as simulations.

        ### Limitations
        The financial ledger is an educational simulation and is not a legally compliant accounting system.
        Demonstration role views are not production authentication.
        The assistant is rule-based and is not a large language model.

        ### Author
        Portfolio project for a Computer Science engineer specializing in Artificial Intelligence and Data Science, targeting junior data, BI, ERP, and SAP analytics roles in the Rhine-Neckar region.
        """
    )
