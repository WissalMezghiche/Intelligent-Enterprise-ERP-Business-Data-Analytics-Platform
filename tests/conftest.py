from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("ENTERPRISEIQ_PROFILE", "small")


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def prepared_platform(tmp_path_factory):
    """Build a small warehouse once for integration and API tests."""
    from enterpriseiq.config.settings import reset_settings_cache
    from enterpriseiq.orchestration.pipeline import run_pipeline

    reset_settings_cache()
    summary = run_pipeline(profile="small")
    return summary
