"""End-to-end EnterpriseIQ pipeline."""

from __future__ import annotations

import argparse
import json
import time
import uuid
from datetime import datetime, timezone

from enterpriseiq.business_rules.three_way_match import run_three_way_matching
from enterpriseiq.config.logging import configure_logging, get_logger
from enterpriseiq.config.settings import get_settings, reset_settings_cache
from enterpriseiq.data_generation.generator import generate_erp_dataset, persist_raw_dataset
from enterpriseiq.data_products.catalog import build_data_products
from enterpriseiq.database.connection import get_connection
from enterpriseiq.database.schema import apply_schema
from enterpriseiq.ingestion.bronze import ingest_raw_to_bronze
from enterpriseiq.machine_learning.train import train_all_models
from enterpriseiq.process_mining.analyzer import run_process_mining
from enterpriseiq.quality.engine import run_quality_checks
from enterpriseiq.semantic.kpis import persist_kpi_registry
from enterpriseiq.transformations.gold import build_gold_layer
from enterpriseiq.transformations.silver import build_silver_layer

logger = get_logger(__name__)


def run_pipeline(profile: str | None = None, skip_training: bool = False) -> dict:
    configure_logging()
    settings = get_settings()
    profile = profile or settings.profile
    run_id = str(uuid.uuid4())
    started = datetime.now(timezone.utc).replace(tzinfo=None)
    t0 = time.perf_counter()
    apply_schema()

    gen_start = time.perf_counter()
    tables = generate_erp_dataset(profile)
    persist_raw_dataset(tables, profile)
    generation_seconds = time.perf_counter() - gen_start

    ingest_raw_to_bronze(profile)
    build_silver_layer(profile)
    build_gold_layer(profile)
    run_quality_checks()
    persist_kpi_registry()
    run_three_way_matching()
    mining = run_process_mining()
    training_seconds = 0.0
    model_metrics = {}
    if not skip_training:
        train_start = time.perf_counter()
        model_metrics = train_all_models()
        training_seconds = time.perf_counter() - train_start
    build_data_products()
    pipeline_seconds = time.perf_counter() - t0
    finished = datetime.now(timezone.utc).replace(tzinfo=None)

    with get_connection(read_only=False) as conn:
        conn.execute(
            """
            INSERT INTO meta.pipeline_runs
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                run_id,
                profile,
                started,
                finished,
                "SUCCESS",
                "Pipeline completed",
                generation_seconds,
                pipeline_seconds,
                training_seconds,
            ],
        )

    summary = {
        "run_id": run_id,
        "profile": profile,
        "generation_seconds": round(generation_seconds, 3),
        "pipeline_seconds": round(pipeline_seconds, 3),
        "training_seconds": round(training_seconds, 3),
        "row_counts": {name: int(len(df)) for name, df in tables.items()},
        "process_mining": mining,
        "model_metrics": {k: v.get("metrics") for k, v in model_metrics.items()} if model_metrics else {},
    }
    report_path = settings.resolve(settings.reports_dir) / f"pipeline_run_{profile}.json"
    report_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    logger.info("Pipeline completed in %.2fs", pipeline_seconds)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the EnterpriseIQ pipeline")
    parser.add_argument("--profile", default=None)
    parser.add_argument("--skip-training", action="store_true")
    args = parser.parse_args()
    reset_settings_cache()
    summary = run_pipeline(profile=args.profile, skip_training=args.skip_training)
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
