# EnterpriseIQ — Intelligent Enterprise ERP & Business Data Analytics Platform

EnterpriseIQ is a production-inspired analytical platform for the fictional company **RheinWorks Industrial Group**. It converts synthetic ERP transactions into governed data products, KPIs, process-mining insights, explainable risk indicators, and executive dashboards.

The project is designed as a portfolio system for junior Data Engineering, Business Intelligence, ERP, and SAP Analytics roles. SAP product names are used only as architectural inspiration. This repository is not affiliated with SAP.

## Business problem

RheinWorks operates in Mannheim, Walldorf, Stuttgart, Karlsruhe, Rotterdam, and Lyon. The company faces fragmented data, delayed purchasing, supplier performance issues, duplicate invoices, inventory imbalance, slow approvals, and limited self-service analytics.

## Solution overview

Synthetic ERP generation → Bronze ingestion → Silver validation and quarantine → Gold star schemas → KPI services → Streamlit dashboards and FastAPI endpoints.

## Live demo

A public Streamlit URL is not claimed. Local execution was verified at `http://localhost:8501` and the API at `http://127.0.0.1:8000`. Publishing to Streamlit Community Cloud requires the project owner's GitHub and Streamlit accounts.

## Architecture

See `docs/architecture/diagrams.md` and `docs/architecture/architecture_design.md`.

## Main features

- Deterministic synthetic ERP generation with small, standard, and large profiles
- Bronze / Silver / Gold medallion pipeline
- dbt staging, intermediate, and mart models
- Six governed data products with YAML/JSON contracts
- Executive, procurement, supplier, finance, sales, and inventory analytics
- Three-way invoice matching with explanations
- P2P and O2C process mining
- Delivery-risk, invoice-anomaly, and spend-forecast models
- Rule-based business assistant
- Data quality, lineage, and catalog
- Independently runnable FastAPI service

## Technology stack

Python, SQL, DuckDB, Parquet, Pandas, PyArrow, dbt Core, dbt-duckdb, Pandera, scikit-learn, PM4Py, FastAPI, Streamlit, Plotly, Pytest, Ruff, GitHub Actions.

## SAP conceptual mapping

| SAP ecosystem concept | EnterpriseIQ implementation |
|---|---|
| SAP S/4HANA | Synthetic ERP transactional data |
| SAP MM | Procurement and material management modules |
| SAP SD | Sales and distribution analytics |
| SAP FI/CO | Financial and controlling analytics |
| SAP Ariba | Supplier and procurement intelligence |
| SAP Datasphere | Analytical modeling and semantic data layer |
| SAP Business Data Cloud | Governed business data products |
| SAP Analytics Cloud | Executive analytics and planning dashboards |
| SAP Databricks | Data engineering and machine learning concepts |
| SAP Signavio | Process mining and business process analysis |
| SAP Fiori | Enterprise-inspired user experience |
| SAP OData services | Optional sandbox integration or mock API |

## Installation

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -e .
```

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
```

## Quick start

```powershell
$env:ENTERPRISEIQ_PROFILE = "small"
python -m enterpriseiq.orchestration.pipeline --profile small
streamlit run app.py
```

Optional API:

```powershell
uvicorn enterpriseiq.api.main:app --host 127.0.0.1 --port 8000
```

## Testing

```powershell
pytest tests --cov=enterpriseiq --cov-report=term-missing
ruff check src tests pages app.py
```

## API examples

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/kpis
curl -X POST http://127.0.0.1:8000/api/v1/assistant/query -H "Content-Type: application/json" -d "{\"question\":\"Which invoices require manual review?\"}"
```

## Screenshots

These images were captured from the running local application on the small data profile.

![Executive overview](docs/screenshots/executive_overview.png)

![Procurement](docs/screenshots/procurement.png)

![Finance](docs/screenshots/finance.png)

![Process mining](docs/screenshots/process_mining.png)

![Business assistant](docs/screenshots/assistant.png)

## Measured results

Measured on the small profile, 2026-12-12, Dell Latitude 5330:

- Pipeline: 11.63 seconds, including 1.55 seconds of generation and 1.34 seconds of model training.
- dbt: 10 models succeeded; 5 data tests passed.
- Pytest: 57 passed. Measured coverage on the coverage run: 89%.
- Ruff: passed.
- Data quality score: 0.9999. Four invalid records were quarantined.
- Journal documents: 0 unbalanced.
- Executive KPIs from the API: revenue EUR 497,584.97, procurement spend EUR 780,344.10, gross margin 33.4%, supplier on-time delivery 45.6%.
- Delivery-risk logistic regression on the temporal holdout: precision 0.632, recall 0.632, F1 0.632, ROC-AUC 0.635.
- Invoice anomaly detector versus synthetic labels: precision 0.212, recall 1.000, F1 0.350.
- Seasonal spend regression versus naive seasonal baseline: MAE 10,568.66 versus 13,703.80.

Saved artifacts: `reports/model_metrics.json`, `reports/coverage.xml`, `reports/pipeline_run_small.json`.

## Repository structure

```text
app.py
pages/
src/enterpriseiq/
dbt/
data/
contracts/
models/
docs/
tests/
scripts/
```

## Limitations

See `docs/architecture/known_limitations.md`.

## Author

Portfolio project for a Computer Science engineer with a Master's degree in Artificial Intelligence and Data Science, prepared for junior data, BI, ERP, and SAP analytics applications in the Rhine-Neckar region.

## License

MIT
