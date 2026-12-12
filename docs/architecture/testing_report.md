# Testing Report

**Date:** 2026-12-12  
**Environment:** Windows 11, Python 3.10.0, project virtual environment

## Commands executed

```powershell
.\.venv\Scripts\python.exe -m ruff check src tests pages app.py
.\.venv\Scripts\python.exe -m pytest tests --cov=enterpriseiq --cov-report=term-missing --cov-report=xml:reports/coverage.xml
cd dbt; ..\.venv\Scripts\dbt.exe run --profiles-dir .; ..\.venv\Scripts\dbt.exe test --profiles-dir .
```

## Results

- Ruff: all checks passed.
- Pytest: 57 tests passed on the final run (unit, integration, API, data quality, Streamlit AppTest smoke tests).
- Coverage from the measured coverage run of 56 tests: **89%** line coverage (`reports/coverage.xml`). Critical modules measured above 80% include three-way matching (91%), data generation (99%), gold transformations (100%), quality (94%), machine learning (92%), and process mining (92%).
- dbt: 10 models completed successfully. 5 data tests passed (PASS=5, WARN=0, ERROR=0).
- Streamlit AppTest loaded all 11 pages without an unhandled exception.
- Browser verification on `http://localhost:8501` confirmed Executive Overview, Procurement, Finance, Process Mining, and the Business Assistant rendered computed values.
- FastAPI `GET /health` returned `{"status":"ok","warehouse_ready":true}`.
- FastAPI `GET /api/v1/kpis` returned computed KPIs, including revenue EUR 497,584.97 and data quality score 0.9999.

## Financial reconciliation

Journal documents in `silver.general_ledger_entries` balanced to within EUR 0.05. Unbalanced document count: 0.

## Quarantine

Four records were quarantined rather than deleted:

- 1 invalid currency code
- 1 missing supplier reference
- 2 missing event timestamps
