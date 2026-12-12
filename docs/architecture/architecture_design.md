# Architecture Design Document

## Purpose

EnterpriseIQ is a modular analytical platform that converts synthetic ERP transactions into governed data products, KPIs, process insights, and decision-support dashboards.

## Design choice

A modular monolith is used instead of microservices. The laptop constraint, zero-budget requirement, and need for a single Streamlit deployment make distributed infrastructure unnecessary.

## Layers

1. Source simulation: synthetic RheinWorks ERP extracts.
2. Generation: deterministic Python generator with seed 42.
3. Ingestion: checksum-based Bronze Parquet load.
4. Bronze: immutable raw tables plus batch metadata.
5. Silver: typed, standardized, validated tables and quarantine.
6. Gold: star schemas and current inventory balances.
7. Semantic layer: KPI registry.
8. ML services: delivery risk, invoice anomalies, spend forecasting.
9. Process mining: PM4Py plus pandas/NetworkX-compatible metrics.
10. Service layer: shared by Streamlit and FastAPI.
11. BI frontend: Streamlit multipage application.
12. Governance: quality results, lineage, contracts, catalog.
13. Quality engineering: Pytest, Ruff, GitHub Actions.

## Runtime path

The application runtime uses Python and DuckDB. dbt models provide a documented transformation and test layer on the same DuckDB warehouse.

## Trade-offs

- DuckDB is used instead of a warehouse cluster because the project must run offline on one laptop.
- Streamlit calls the service layer directly so a public demo does not depend on a second hosted API.
- The assistant is rule-based so the platform remains usable without a paid LLM.
- SAP concepts are mapped conceptually. Genuine SAP integration is optional and was not required for the core system.
