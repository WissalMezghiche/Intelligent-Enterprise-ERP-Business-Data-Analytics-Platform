"""Shared Streamlit layout helpers."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from enterpriseiq.services.platform import PlatformService

CSS_PATH = Path(__file__).with_name("theme.css")

ROLE_PAGES = {
    "Executive": [
        "Executive Overview",
        "Finance",
        "Sales",
        "AI Risk Center",
        "Business Assistant",
        "System Information",
    ],
    "Procurement Analyst": [
        "Executive Overview",
        "Procurement",
        "Suppliers",
        "Process Mining",
        "AI Risk Center",
        "Business Assistant",
        "System Information",
    ],
    "Financial Analyst": [
        "Executive Overview",
        "Finance",
        "Sales",
        "Data Governance",
        "Business Assistant",
        "System Information",
    ],
    "Data Engineer": [
        "Executive Overview",
        "Data Governance",
        "Process Mining",
        "AI Risk Center",
        "System Information",
    ],
}


def apply_theme() -> None:
    css = CSS_PATH.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def get_service() -> PlatformService:
    if "platform_service" not in st.session_state:
        with st.spinner("Initializing EnterpriseIQ analytical warehouse..."):
            st.session_state["platform_service"] = PlatformService(auto_init=True)
    return st.session_state["platform_service"]


def render_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="eiq-hero">
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_filters(service: PlatformService) -> dict:
    st.sidebar.markdown("### EnterpriseIQ")
    st.sidebar.caption("RheinWorks Industrial Group")
    role = st.sidebar.selectbox(
        "Demonstration role view",
        list(ROLE_PAGES.keys()),
        help="Simulated role views for demonstration only. This is not production authentication.",
    )
    st.sidebar.caption("Demonstration role views are not production-grade authorization.")
    locations = service.locations()
    location_options = ["All"] + locations["location_name"].tolist()
    location_name = st.sidebar.selectbox("Business location", location_options)
    location_id = None
    if location_name != "All":
        location_id = locations.loc[locations["location_name"] == location_name, "location_id"].iloc[0]
    business_unit = st.sidebar.selectbox(
        "Business unit",
        ["All"] + sorted(locations["business_unit"].dropna().unique().tolist()),
    )
    date_from = st.sidebar.date_input("Date from", value=None)
    date_to = st.sidebar.date_input("Date to", value=None)
    st.session_state["demo_role"] = role
    return {
        "role": role,
        "location_id": location_id,
        "location_name": location_name,
        "business_unit": business_unit,
        "date_from": str(date_from) if date_from else None,
        "date_to": str(date_to) if date_to else None,
    }


def kpi_card(label: str, value: str, hint: str = "") -> None:
    st.markdown(
        f"""
        <div class="eiq-kpi">
          <div class="label">{label}</div>
          <div class="value">{value}</div>
          <div class="hint">{hint}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def download_csv(df: pd.DataFrame, filename: str, label: str = "Download CSV") -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=filename, mime="text/csv")


def empty_state(message: str) -> None:
    st.info(message)


def error_state(message: str) -> None:
    st.error(message)
