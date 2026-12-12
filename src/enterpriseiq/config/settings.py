"""Application configuration loaded from YAML and environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]
CONFIG_DIR = ROOT_DIR / "configs"


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="ENTERPRISEIQ_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "local"
    profile: str = "standard"
    seed: int = 42
    data_dir: Path = Path("data")
    duckdb_path: Path = Path("data/warehouse/enterpriseiq.duckdb")
    log_level: str = "INFO"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    price_tolerance: float = 0.02
    qty_tolerance: float = 0.0
    assistant_row_limit: int = 200
    demo_role: str = "Executive"
    postgres_dsn: str | None = None

    project_name: str = "EnterpriseIQ"
    company_name: str = "RheinWorks Industrial Group"
    version: str = "1.0.0"
    primary_currency: str = "EUR"

    raw_dir: Path = Path("data/raw")
    bronze_dir: Path = Path("data/bronze")
    silver_dir: Path = Path("data/silver")
    gold_dir: Path = Path("data/gold")
    quarantine_dir: Path = Path("data/quarantine")
    evaluation_dir: Path = Path("data/evaluation")
    warehouse_dir: Path = Path("data/warehouse")
    models_dir: Path = Path("models")
    contracts_dir: Path = Path("contracts")
    reports_dir: Path = Path("reports")
    logs_dir: Path = Path("logs")

    completeness_weight: float = 0.20
    uniqueness_weight: float = 0.20
    validity_weight: float = 0.20
    consistency_weight: float = 0.15
    referential_weight: float = 0.15
    timeliness_weight: float = 0.10

    p2p_sla_days: int = 45
    o2c_sla_days: int = 30
    approval_sla_days: int = 5
    default_page_size: int = 50
    max_page_size: int = 200
    amount_tolerance: float = 1.0
    ml_random_state: int = 42

    root_dir: Path = Field(default=ROOT_DIR)

    def resolve(self, path: Path | str) -> Path:
        candidate = Path(path)
        if candidate.is_absolute():
            return candidate
        return (self.root_dir / candidate).resolve()

    @property
    def duckdb_file(self) -> Path:
        return self.resolve(self.duckdb_path)

    def ensure_directories(self) -> None:
        for path in (
            self.raw_dir,
            self.bronze_dir,
            self.silver_dir,
            self.gold_dir,
            self.quarantine_dir,
            self.evaluation_dir,
            self.warehouse_dir,
            self.models_dir,
            self.contracts_dir,
            self.reports_dir,
            self.logs_dir,
        ):
            self.resolve(path).mkdir(parents=True, exist_ok=True)


def load_yaml_settings() -> dict[str, Any]:
    settings_yaml = _read_yaml(CONFIG_DIR / "settings.yaml")
    project = settings_yaml.get("project", {})
    paths = settings_yaml.get("paths", {})
    matching = settings_yaml.get("matching", {})
    quality = settings_yaml.get("quality", {})
    assistant = settings_yaml.get("assistant", {})
    api = settings_yaml.get("api", {})
    process_mining = settings_yaml.get("process_mining", {})
    ml = settings_yaml.get("ml", {})
    merged: dict[str, Any] = {}
    merged.update(
        {
            "project_name": project.get("name", "EnterpriseIQ"),
            "company_name": project.get("company", "RheinWorks Industrial Group"),
            "version": project.get("version", "1.0.0"),
            "seed": project.get("seed", 42),
            "primary_currency": project.get("primary_currency", "EUR"),
        }
    )
    merged.update(paths)
    merged.update(matching)
    merged.update(
        {
            "completeness_weight": quality.get("completeness_weight", 0.20),
            "uniqueness_weight": quality.get("uniqueness_weight", 0.20),
            "validity_weight": quality.get("validity_weight", 0.20),
            "consistency_weight": quality.get("consistency_weight", 0.15),
            "referential_weight": quality.get("referential_weight", 0.15),
            "timeliness_weight": quality.get("timeliness_weight", 0.10),
        }
    )
    merged.update(
        {
            "assistant_row_limit": assistant.get("row_limit", 200),
            "default_page_size": api.get("default_page_size", 50),
            "max_page_size": api.get("max_page_size", 200),
            "p2p_sla_days": process_mining.get("p2p_sla_days", 45),
            "o2c_sla_days": process_mining.get("o2c_sla_days", 30),
            "approval_sla_days": process_mining.get("approval_sla_days", 5),
            "ml_random_state": ml.get("random_state", 42),
        }
    )
    return merged


def is_hosted_runtime() -> bool:
    """True on Streamlit Community Cloud, where the repository mount is read-only."""
    runtime_env = os.getenv("STREAMLIT_RUNTIME_ENV", "").lower()
    runtime_environment = os.getenv("STREAMLIT_RUNTIME_ENVIRONMENT", "").lower()
    cwd = os.getcwd().replace("\\", "/")
    return any(
        (
            bool(os.getenv("STREAMLIT_SHARING_MODE")),
            runtime_env == "cloud",
            runtime_environment == "cloud",
            cwd.startswith("/mount/src/"),
            os.getenv("USER") == "appuser",
        )
    )


def _apply_hosted_runtime(settings: Settings) -> None:
    if not is_hosted_runtime():
        return
    runtime_root = Path(os.getenv("ENTERPRISEIQ_RUNTIME_ROOT", "/tmp/enterpriseiq"))
    runtime_root.mkdir(parents=True, exist_ok=True)
    settings.root_dir = runtime_root
    if not os.getenv("ENTERPRISEIQ_PROFILE"):
        settings.profile = "small"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env", override=False)
    yaml_values = load_yaml_settings()
    settings = Settings(**{k: v for k, v in yaml_values.items() if v is not None})
    _apply_hosted_runtime(settings)
    settings.ensure_directories()
    return settings


def load_profile(profile_name: str | None = None) -> dict[str, Any]:
    profiles = _read_yaml(CONFIG_DIR / "profiles.yaml")
    name = profile_name or get_settings().profile
    if name not in profiles:
        raise ValueError(f"Unknown data profile '{name}'. Available: {sorted(profiles)}")
    profile = dict(profiles[name])
    profile["name"] = name
    profile["seed"] = get_settings().seed
    return profile


def reset_settings_cache() -> None:
    get_settings.cache_clear()
