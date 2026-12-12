"""EnterpriseIQ Streamlit entrypoint with controlled navigation."""

import streamlit as st

st.set_page_config(
    page_title="EnterpriseIQ",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from enterpriseiq.ui.pages import (
    page_ai_risk,
    page_assistant,
    page_executive,
    page_finance,
    page_governance,
    page_inventory,
    page_process_mining,
    page_procurement,
    page_sales,
    page_suppliers,
    page_system,
)

PAGES = [
    st.Page(page_executive, title="Executive Overview", default=True),
    st.Page(page_procurement, title="Procurement"),
    st.Page(page_suppliers, title="Suppliers"),
    st.Page(page_finance, title="Finance"),
    st.Page(page_sales, title="Sales"),
    st.Page(page_inventory, title="Inventory"),
    st.Page(page_process_mining, title="Process Mining"),
    st.Page(page_ai_risk, title="AI Risk Center"),
    st.Page(page_governance, title="Data Governance"),
    st.Page(page_assistant, title="Business Assistant"),
    st.Page(page_system, title="System Information"),
]

navigation = st.navigation(PAGES)
navigation.run()
