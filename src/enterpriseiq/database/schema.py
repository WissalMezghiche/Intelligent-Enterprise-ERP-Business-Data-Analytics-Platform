"""Warehouse schemas for bronze, silver, gold, quality, ML, and governance."""

from __future__ import annotations

from enterpriseiq.database.connection import get_connection

SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS quality;
CREATE SCHEMA IF NOT EXISTS ml;
CREATE SCHEMA IF NOT EXISTS governance;
CREATE SCHEMA IF NOT EXISTS meta;

CREATE TABLE IF NOT EXISTS meta.pipeline_runs (
    run_id VARCHAR PRIMARY KEY,
    profile VARCHAR,
    started_at TIMESTAMP,
    finished_at TIMESTAMP,
    status VARCHAR,
    message VARCHAR,
    generation_seconds DOUBLE,
    pipeline_seconds DOUBLE,
    training_seconds DOUBLE
);

CREATE TABLE IF NOT EXISTS meta.ingestion_log (
    batch_id VARCHAR,
    source_name VARCHAR,
    source_path VARCHAR,
    bronze_path VARCHAR,
    row_count BIGINT,
    checksum VARCHAR,
    ingested_at TIMESTAMP,
    status VARCHAR
);

CREATE TABLE IF NOT EXISTS quality.results (
    rule_id VARCHAR,
    rule_description VARCHAR,
    dataset VARCHAR,
    dimension VARCHAR,
    executed_at TIMESTAMP,
    records_evaluated BIGINT,
    failed_records BIGINT,
    severity VARCHAR,
    status VARCHAR,
    remediation VARCHAR
);

CREATE TABLE IF NOT EXISTS quality.quarantine (
    dataset VARCHAR,
    record_key VARCHAR,
    rejection_reason VARCHAR,
    payload VARCHAR,
    quarantined_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS governance.data_products (
    product_id VARCHAR PRIMARY KEY,
    business_name VARCHAR,
    description VARCHAR,
    business_owner VARCHAR,
    technical_owner VARCHAR,
    classification VARCHAR,
    refresh_timestamp TIMESTAMP,
    quality_score DOUBLE,
    source_lineage VARCHAR,
    version VARCHAR,
    limitations VARCHAR,
    associated_kpis VARCHAR,
    schema_json VARCHAR
);

CREATE TABLE IF NOT EXISTS governance.lineage (
    source_object VARCHAR,
    target_object VARCHAR,
    transformation VARCHAR,
    layer VARCHAR
);

CREATE TABLE IF NOT EXISTS governance.kpi_registry (
    kpi_id VARCHAR PRIMARY KEY,
    kpi_name VARCHAR,
    definition VARCHAR,
    formula VARCHAR,
    grain VARCHAR,
    unit VARCHAR,
    owner VARCHAR,
    source_tables VARCHAR
);

CREATE TABLE IF NOT EXISTS ml.model_registry (
    model_id VARCHAR,
    model_name VARCHAR,
    version VARCHAR,
    trained_at TIMESTAMP,
    dataset_version VARCHAR,
    feature_definitions VARCHAR,
    metrics_json VARCHAR,
    config_json VARCHAR,
    artifact_path VARCHAR,
    PRIMARY KEY (model_id, version)
);
"""


def apply_schema() -> None:
    with get_connection(read_only=False) as conn:
        conn.execute(SCHEMA_SQL)
