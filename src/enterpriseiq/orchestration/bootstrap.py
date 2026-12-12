"""Ensure the analytical warehouse exists for Streamlit and API startup."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from enterpriseiq.config.logging import configure_logging, get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import table_exists, warehouse_path
from enterpriseiq.orchestration.pipeline import run_pipeline

logger = get_logger(__name__)


def _default_profile() -> str:
    return get_settings().profile


@contextmanager
def _pipeline_lock(lock_path: Path) -> Iterator[None]:
    """One startup pipeline at a time. Streamlit can execute the entrypoint twice."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    handle = lock_path.open("a+")
    try:
        if os.name == "nt":
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


def ensure_platform_ready(profile: str | None = None) -> None:
    configure_logging()
    lock_path = get_settings().resolve(get_settings().warehouse_dir) / ".pipeline.lock"
    with _pipeline_lock(lock_path):
        path = warehouse_path()
        if path.exists() and table_exists("fact_sales", "gold"):
            return
        selected = profile or _default_profile()
        logger.info("Warehouse missing or incomplete. Running pipeline with profile=%s", selected)
        run_pipeline(profile=selected)
