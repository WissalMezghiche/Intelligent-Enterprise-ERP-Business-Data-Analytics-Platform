"""Ensure the analytical warehouse exists for Streamlit and API startup."""

from __future__ import annotations

from enterpriseiq.config.logging import configure_logging, get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import table_exists, warehouse_path
from enterpriseiq.orchestration.pipeline import run_pipeline

logger = get_logger(__name__)


def _default_profile() -> str:
    return get_settings().profile


def ensure_platform_ready(profile: str | None = None) -> None:
    configure_logging()
    path = warehouse_path()
    if path.exists() and table_exists("fact_sales", "gold"):
        return
    selected = profile or _default_profile()
    logger.info("Warehouse missing or incomplete. Running pipeline with profile=%s", selected)
    run_pipeline(profile=selected)
