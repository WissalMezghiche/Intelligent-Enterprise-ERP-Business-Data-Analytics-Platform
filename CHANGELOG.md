# Changelog

All notable changes to EnterpriseIQ are documented in this file.

## [1.0.0] - 2026-12-12

### Added

- Initial implementation of the EnterpriseIQ analytical platform for the synthetic RheinWorks Industrial Group scenario.
- Deterministic ERP data generation, medallion pipeline, KPI services, process mining, machine learning, FastAPI, and Streamlit modules.
- Public README with architecture, schemas, workflows, design tokens, and measured small-profile results.
- Community Cloud boot path: small profile and a writable runtime directory.
- Runtime requirements separated from dbt so the dashboard image stays lean.
- Public Streamlit Community Cloud deployment, with a startup lock so the first boot does not read a half-written Parquet file.
