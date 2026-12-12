# Technical Requirements Specification

- Python 3.10 or later compatible runtime
- DuckDB and Parquet as the default analytical store
- dbt Core with dbt-duckdb
- FastAPI independently runnable
- Streamlit multipage UI
- No paid APIs or mandatory cloud billing
- Offline operation after dependencies and data are prepared
- Read-only analytical access
- Deterministic generation with a fixed seed
- Automated tests and GitHub Actions
- Optional Docker and optional PostgreSQL profile
