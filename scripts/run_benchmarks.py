"""Measure actual pipeline and query timings. Targets are not reported as results."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from enterpriseiq.database.connection import query_df
from enterpriseiq.orchestration.pipeline import run_pipeline

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="small")
    args = parser.parse_args()
    process = psutil.Process() if psutil else None
    mem_before = process.memory_info().rss / (1024 * 1024) if process else None
    t0 = time.perf_counter()
    summary = run_pipeline(profile=args.profile)
    elapsed = time.perf_counter() - t0
    q0 = time.perf_counter()
    query_df("SELECT SUM(line_amount_eur) FROM gold.fact_sales")
    query_latency = time.perf_counter() - q0
    mem_after = process.memory_info().rss / (1024 * 1024) if process else None
    warehouse = Path("data/warehouse/enterpriseiq.duckdb")
    report = {
        "profile": args.profile,
        "pipeline_seconds": summary["pipeline_seconds"],
        "generation_seconds": summary["generation_seconds"],
        "training_seconds": summary["training_seconds"],
        "benchmark_wall_seconds": round(elapsed, 3),
        "analytical_query_latency_seconds": round(query_latency, 4),
        "memory_rss_mb_before": None if mem_before is None else round(mem_before, 2),
        "memory_rss_mb_after": None if mem_after is None else round(mem_after, 2),
        "warehouse_size_mb": round(warehouse.stat().st_size / (1024 * 1024), 3) if warehouse.exists() else None,
        "row_counts": summary["row_counts"],
        "note": "These are measured results from this execution, not targets.",
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/benchmark_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
