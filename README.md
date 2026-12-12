# EnterpriseIQ

**Intelligent Enterprise ERP & Business Data Analytics Platform**

[![CI](https://github.com/WissalMezghiche/Intelligent-Enterprise-ERP-Business-Data-Analytics-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/WissalMezghiche/Intelligent-Enterprise-ERP-Business-Data-Analytics-Platform/actions/workflows/ci.yml)
[![Python 3.10](https://img.shields.io/badge/Python-3.10-0B1F33)](https://www.python.org/)
[![DuckDB](https://img.shields.io/badge/Warehouse-DuckDB-0F766E)](https://duckdb.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-5B6B7C)](LICENSE)

EnterpriseIQ is a working analytical platform for the fictional manufacturer **RheinWorks Industrial Group**. It generates a deterministic ERP dataset, lands it in a Bronze / Silver / Gold warehouse, publishes six governed data products, and serves the same metrics through Streamlit dashboards and a read-only FastAPI service.

**Résumé.** Plateforme d’analytics ERP pour un industriel fictif (Mannheim, Walldorf, Stuttgart, Karlsruhe, Rotterdam, Lyon). Données synthétiques, entrepôt DuckDB, qualité avec quarantaine, rapprochement de factures, process mining, trois modèles évalués, assistant à règles, interface et API.

## Live application

**[https://intelligent-enterprise-erp-business-data-analytics-platform-kh.streamlit.app/](https://intelligent-enterprise-erp-business-data-analytics-platform-kh.streamlit.app/)**

Verified on 2026-12-12 after the Community Cloud boot. The cloud log used Python 3.12.16, built the small profile in 8.56 seconds, and rendered the executive page with revenue EUR 497,585, procurement spend EUR 780,344, gross margin 33.4%, inventory EUR 372,917, and supplier on-time delivery 45.6%. Community Cloud does not offer Python 3.10; 3.12 was selected in Advanced settings. The local verified interpreter remains Python 3.10.

SAP product names below are architectural inspiration. This repository is not affiliated with, endorsed by, or certified by SAP. The OData client in this repository is a labeled simulation.

## Contents

1. [What the platform does](#what-the-platform-does)
2. [Measured results](#measured-results)
3. [Design system](#design-system)
4. [Technology](#technology)
5. [Architecture](#architecture)
6. [Workflows](#workflows)
7. [Schemas](#schemas)
8. [Data products and KPIs](#data-products-and-kpis)
9. [Machine learning](#machine-learning)
10. [Application map](#application-map)
11. [API](#api)
12. [Install and run](#install-and-run)
13. [Tests and CI](#tests-and-ci)
14. [Deployment](#deployment)
15. [Screenshots](#screenshots)
16. [SAP conceptual mapping](#sap-conceptual-mapping)
17. [Repository map](#repository-map)
18. [Limitations](#limitations)

## What the platform does

RheinWorks buys materials, receives them, matches supplier invoices, sells finished and traded goods, ships them, posts a simulated general ledger, and tracks inventory across six sites. EnterpriseIQ turns that activity into governed analytics.

| Capability | Where it lives |
|---|---|
| Deterministic ERP generation, seed 42 | `src/enterpriseiq/data_generation/` |
| Bronze ingestion with checksums | `src/enterpriseiq/ingestion/bronze.py` |
| Silver cleaning and quarantine | `src/enterpriseiq/transformations/silver.py` |
| Gold star schemas | `src/enterpriseiq/transformations/gold.py` |
| dbt staging, intermediate, and marts | `dbt/` |
| 13 data-quality rules | `src/enterpriseiq/quality/engine.py` |
| Three-way invoice matching | `src/enterpriseiq/business_rules/three_way_match.py` |
| P2P and O2C process mining | `src/enterpriseiq/process_mining/analyzer.py` |
| Delivery risk, invoice anomaly, spend forecast | `src/enterpriseiq/machine_learning/train.py` |
| KPI registry shared by UI, API, and assistant | `src/enterpriseiq/semantic/kpis.py` |
| Six data-product contracts | `contracts/` |
| Rule-based business assistant | `src/enterpriseiq/assistant/engine.py` |
| Streamlit control tower | `app.py` |
| Read-only analytical API | `src/enterpriseiq/api/main.py` |

Invalid records are written to `quality.quarantine` with a rejection reason. They are not dropped silently.

## Measured results

These figures come from the verified **small** profile on 2026-12-12. The standard and large profiles are configured in `configs/profiles.yaml` and were not the verified run. Re-running training can move model metrics slightly; `reports/model_metrics.json` is the saved evaluation.

| Check | Result |
|---|---|
| Pipeline | 11.63 s, including 1.55 s generation and 1.34 s training |
| dbt | 10 models succeeded, 5 data tests passed |
| Pytest | 57 passed |
| Coverage | 89% on the coverage run |
| Ruff | passed |
| Data quality score | 0.9999 across 13 rules |
| Quarantine | 4 records |
| Unbalanced journal documents | 0 |
| Purchase orders / sales orders | 250 / 350 |
| Process events / GL lines | 4,291 / 3,732 |

| Executive KPI | Value |
|---|---|
| Revenue | EUR 497,584.97 |
| Procurement spend | EUR 780,344.10 |
| Gross margin | 33.4% |
| Supplier on-time delivery | 45.6% |
| Inventory value | EUR 372,917 |
| Open purchase orders | 14 |
| Overdue supplier invoices | 4 |

Three-way match on 253 silver invoices: **Matched 189**, Quantity discrepancy 49, Manual review 5, Price discrepancy 4, Missing goods receipt 3, Duplicate invoice 3. A quantity discrepancy means the invoice quantity is above the ordered quantity or above the received quantity. A partial invoice below the received quantity stays matched.

Process mining: P2P has 250 cases, 7 variants, and an average throughput of 63.3 days. The configured P2P SLA is 45 days, so the computed SLA violation rate is 81.2%. O2C average throughput is 38.5 days. The slowest P2P transition is Invoice Approved → Supplier Payment Posted, about 888 hours. Deviations: repeated approval 5, unexpected loops 5, invoice before goods receipt 3.

## Design system

The interface is a navy control tower with teal accents, white cards, and a cool gray canvas. Tokens live in `src/enterpriseiq/ui/theme.css` and `.streamlit/config.toml`.

| Token | Hex | Role |
|---|---|---|
| Navy | `#0B1F33` | Sidebar, hero start, primary text |
| Navy deep | `#123152` | Sidebar gradient end |
| Teal | `#0F766E` | Streamlit primary color, KPI accent |
| Teal deep | `#134E4A` | Hero gradient end |
| Teal soft | `#D7F3EF` | Soft highlight |
| Canvas | `#F4F6F8` | Application background |
| Card | `#FFFFFF` | KPI and content cards |
| Border | `#D9E1EA` | Card borders |
| Muted | `#5B6B7C` | Labels and hints |
| Hero text | `#D7E4EF` | Subtitles on the navy hero |
| Alert surface | `#FFF7ED` | Review and warning panels |

<table>
  <tr>
    <td style="background:#0B1F33;color:#F4F7FB;padding:14px 18px;font-weight:700;">Navy #0B1F33</td>
    <td style="background:#123152;color:#F4F7FB;padding:14px 18px;font-weight:700;">Deep #123152</td>
    <td style="background:#0F766E;color:#F4F7FB;padding:14px 18px;font-weight:700;">Teal #0F766E</td>
    <td style="background:#134E4A;color:#F4F7FB;padding:14px 18px;font-weight:700;">Teal deep #134E4A</td>
    <td style="background:#F4F6F8;color:#0B1F33;padding:14px 18px;font-weight:700;border:1px solid #D9E1EA;">Canvas #F4F6F8</td>
    <td style="background:#D7F3EF;color:#0B1F33;padding:14px 18px;font-weight:700;">Soft #D7F3EF</td>
  </tr>
</table>

Sidebar navigation, from top to bottom: Executive Overview, Procurement, Suppliers, Finance, Sales, Inventory, Process Mining, AI Risk Center, Data Governance, Business Assistant, System Information. The sidebar also exposes a demonstration role, location, business unit, and date filters. Demonstration roles are views. They are not authentication.

## Technology

Runtime versions are pinned in `requirements.txt` and `pyproject.toml`. dbt is installed from `requirements-dbt.txt` for transformation tests and CI. It is not required to boot the dashboard.

| Area | Tool | Pinned version | Role |
|---|---|---|---|
| Language | Python | 3.10 | Only interpreter used for the verified run |
| Warehouse | DuckDB | 1.1.3 | Analytical database |
| Files | Parquet, CSV | PyArrow 18.1.0 | Raw, bronze, silver, and gold extracts |
| Frames | pandas, NumPy | 2.2.3, 1.26.4 | Generation, features, and exports |
| Transform | dbt Core, dbt-duckdb | 1.8.9, 1.8.4 | Staging, intermediate, marts, tests |
| Quality | Custom SQL rules | — | Six dimensions plus quarantine |
| Contracts | Pandera, PyYAML | 0.20.4, 6.0.2 | Dependency and contract serialization |
| API | FastAPI, Uvicorn, Pydantic | 0.115.6, 0.34.0, 2.10.4 | Read-only HTTP API |
| UI | Streamlit, Plotly, Altair | 1.40.2, 5.24.1, 5.5.0 | Dashboards |
| ML | scikit-learn, joblib | 1.5.2, 1.4.2 | Three evaluated models |
| Process mining | PM4Py, NetworkX | 2.7.11.10, 3.2.1 | Directly-follows graphs |
| Tests | Pytest, pytest-cov, Ruff | 8.3.4, 6.0.0, 0.8.4 | Tests, coverage, lint |
| CI | GitHub Actions | ubuntu-latest | Ruff, pipeline, dbt, pytest, API smoke |
| Container | Docker | optional | `Dockerfile` exposes 8501 and 8000 |

Configuration is `configs/settings.yaml` plus environment variables prefixed with `ENTERPRISEIQ_`. The primary currency is EUR. The random seed is 42. Price tolerance for matching is 2%. Quantity tolerance is 0.

## Architecture

```mermaid
flowchart TB
  subgraph sources [Sources]
    Gen[Synthetic ERP generator]
  end
  subgraph lake [Medallion warehouse]
    Raw[Raw CSV and Parquet]
    Bronze[Bronze immutable tables]
    Silver[Silver validated tables]
    Quarantine[quality.quarantine]
    Gold[Gold star schemas]
  end
  subgraph semantics [Semantics]
    KPI[KPI registry]
    Products[Six data products]
    ML[Three ML models]
    PM[Process mining]
    Match[Three-way match]
  end
  subgraph serve [Serving]
    Service[PlatformService]
    UI[Streamlit]
    API[FastAPI]
  end
  Gen --> Raw --> Bronze --> Silver
  Silver --> Quarantine
  Silver --> Gold
  Gold --> KPI
  Gold --> Products
  Gold --> ML
  Gold --> PM
  Gold --> Match
  KPI --> Service
  Products --> Service
  ML --> Service
  PM --> Service
  Match --> Service
  Service --> UI
  Service --> API
```

DuckDB schemas: `bronze`, `silver`, `gold`, `quality`, `ml`, `governance`, `meta`, plus dbt schemas `dbt_staging`, `dbt_intermediate`, and `dbt_marts`.

```mermaid
flowchart LR
  Raw[Raw extracts] --> Bronze[Bronze]
  Bronze --> Silver[Silver]
  Silver --> Gold[Gold]
  Silver --> Q[Quarantine]
  Gold --> Mart[dbt marts]
```

The full diagram set is in [`docs/architecture/diagrams.md`](docs/architecture/diagrams.md). The design note is [`docs/architecture/architecture_design.md`](docs/architecture/architecture_design.md).

## Workflows

### 1. Local analytical workflow

```mermaid
flowchart TD
  A[Create the virtual environment] --> B[Install requirements-dev and the package]
  B --> C["Run the pipeline with --profile small"]
  C --> D[dbt run and dbt test]
  D --> E[streamlit run app.py]
  C --> F[uvicorn API on port 8000]
```

### 2. Pipeline

```mermaid
flowchart TD
  A[Generate synthetic ERP with seed 42] --> B[Persist raw CSV, Parquet, and a manifest]
  B --> C[Ingest Bronze and skip unchanged checksums]
  C --> D[Build Silver and quarantine invalid rows]
  D --> E[Build Gold dimensions and facts]
  E --> F[Run 13 quality rules]
  F --> G[Publish the KPI registry]
  G --> H[Classify invoices]
  H --> I[Mine P2P and O2C]
  I --> J[Train and evaluate three models]
  J --> K[Publish data products and contracts]
  K --> L[Write meta.pipeline_runs]
```

Command:

```powershell
python -m enterpriseiq.orchestration.pipeline --profile small
```

### 3. Purchase-to-pay

```mermaid
flowchart LR
  PR[Requisition] --> AP[Approval]
  AP --> PO[Purchase order]
  PO --> CF[Supplier confirmation]
  CF --> GR[Goods receipt]
  GR --> INV[Supplier invoice]
  INV --> M[Three-way match]
  M --> IA[Invoice approval]
  IA --> PAY[Payment]
```

### 4. Order-to-cash

```mermaid
flowchart LR
  SO[Sales order] --> CF[Confirmation]
  CF --> AV[Availability]
  AV --> SH[Shipment]
  SH --> INV[Customer invoice]
  INV --> PAY[Customer payment]
```

### 5. Three-way matching

```mermaid
flowchart TD
  PO[Purchase order] --> E[Matching engine]
  GR[Goods receipt] --> E
  INV[Supplier invoice] --> E
  E --> S{Status}
  S --> M[Matched]
  S --> P[Price discrepancy]
  S --> Q[Quantity discrepancy]
  S --> G[Missing goods receipt]
  S --> D[Duplicate invoice]
  S --> R[Manual review required]
```

### 6. Machine learning

```mermaid
flowchart LR
  F[Features available before the outcome] --> S[Temporal 75/25 split]
  S --> B[Baseline]
  S --> C[Candidate model]
  B --> EV[Precision, recall, F1, ROC-AUC, PR-AUC or MAE, RMSE, WAPE]
  C --> EV
  EV --> Card[Model card and reports/model_metrics.json]
```

### 7. Continuous integration

```mermaid
flowchart LR
  Push[Push or pull request] --> Py[Python 3.10]
  Py --> Deps[Install requirements-dev]
  Deps --> Ruff[Ruff]
  Ruff --> Pipe[Small pipeline]
  Pipe --> Dbt[dbt run and dbt test]
  Dbt --> PyTest[Pytest with coverage]
  PyTest --> Smoke[API health smoke]
```

The workflow file is [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

### 8. Public deployment

```mermaid
flowchart LR
  GH[Public GitHub repository] --> Cloud[Streamlit Community Cloud]
  Cloud --> App[app.py]
  App --> Boot[Generate the small profile on first boot]
  Boot --> Warehouse["Writable warehouse under /tmp/enterpriseiq"]
  Dev[Local machine] --> API[FastAPI on port 8000]
  Dev --> Docker[Optional Docker image]
```

## Schemas

### Profiles

| Profile | Suppliers | Customers | Materials | Purchase orders | Sales orders | History | Use |
|---|---:|---:|---:|---:|---:|---:|---|
| small | 40 | 60 | 80 | 250 | 350 | 18 months | Tests, CI, and Community Cloud |
| standard | 250 | 500 | 1,000 | 8,000 | 12,000 | 24 months | Local demonstration |
| large | 400 | 800 | 1,500 | 16,000 | 24,000 | 30 months | Optional scale experiment |

### Master data

| Table | Grain | Important columns |
|---|---|---|
| companies | company | company_id, company_name, currency_code |
| business_locations | location | location_id, city, country_code, business_unit |
| departments | department | department_id, department_name, location_id |
| cost_centers | cost center | cost_center_id, department_id, location_id |
| suppliers | supplier | supplier_id, reliability_score, lead_time_days, payment_terms_code |
| supplier_contracts | contract | contract_id, supplier_id, contract_start, contract_end |
| customers | customer | customer_id, segment, sales_location_id |
| materials | material | material_id, category_id, standard_cost_eur, reorder_point |
| material_categories | category | category_id, category_name |
| warehouses | warehouse | warehouse_id, location_id, capacity_units |
| employees | employee | employee_id, department_id, location_id |
| currency_rates | date and pair | rate_date, from_currency, to_currency, rate |
| calendar | date | calendar_date, fiscal_period, is_business_day |

### Transactions

| Table | Grain |
|---|---|
| purchase_requisitions | requisition |
| purchase_orders | purchase order |
| purchase_order_items | purchase order line |
| goods_receipts | receipt line |
| supplier_invoices / supplier_invoice_items | invoice / invoice line |
| supplier_payments | payment |
| sales_orders / sales_order_items | sales order / sales line |
| shipments | shipment line |
| customer_invoices / customer_payments | customer invoice / payment |
| inventory_movements | movement |
| inventory_snapshots | material, warehouse, date |
| general_ledger_entries | journal line |
| budgets | cost center and month |
| quality_incidents | incident |
| process_events | event |

### Gold model

```mermaid
erDiagram
  DIM_SUPPLIER ||--o{ FACT_PROCUREMENT : supplier
  DIM_MATERIAL ||--o{ FACT_PROCUREMENT : material
  DIM_DATE ||--o{ FACT_PROCUREMENT : order_date
  DIM_LOCATION ||--o{ FACT_PROCUREMENT : location
  DIM_CUSTOMER ||--o{ FACT_SALES : customer
  DIM_MATERIAL ||--o{ FACT_SALES : material
  DIM_DATE ||--o{ FACT_FINANCE : posting_date
  DIM_COST_CENTER ||--o{ FACT_FINANCE : cost_center
```

| Gold object | Grain |
|---|---|
| dim_date, dim_company, dim_location, dim_cost_center, dim_currency | conformed dimensions |
| dim_supplier, dim_customer, dim_material, dim_warehouse | conformed dimensions |
| fact_procurement | purchase order item |
| fact_supplier_performance | supplier |
| fact_sales | sales order item, cancelled orders excluded |
| fact_inventory_movements | inventory movement |
| fact_inventory_snapshots | material, warehouse, snapshot date |
| inventory_current | material and warehouse, summed from movements |
| fact_finance | general-ledger line |
| fact_invoice_matching | supplier invoice |
| fact_process_performance | process case |

Current stock is the sum of movements. Snapshot rows are history and are not added together to produce the current balance.

### dbt lineage

```mermaid
flowchart LR
  po[silver.purchase_orders] --> stg_po[stg_purchase_orders]
  poi[silver.purchase_order_items] --> stg_poi[stg_purchase_order_items]
  stg_po --> int_p[int_procurement_items]
  stg_poi --> int_p
  int_p --> mart_p[mart_procurement_spend]
  so[silver.sales_orders] --> stg_so[stg_sales_orders]
  soi[silver.sales_order_items] --> stg_soi[stg_sales_order_items]
  stg_so --> int_s[int_sales_items]
  stg_soi --> int_s
  int_s --> mart_s[mart_sales_performance]
  gl[silver.general_ledger_entries] --> stg_gl[stg_gl]
  stg_gl --> mart_f[mart_finance_monthly]
```

dbt reads `../data/warehouse/enterpriseiq.duckdb` from `dbt/profiles.yml`.

### Quality model

| Dimension | Weight |
|---|---:|
| Completeness | 0.20 |
| Uniqueness | 0.20 |
| Validity | 0.20 |
| Consistency | 0.15 |
| Referential integrity | 0.15 |
| Timeliness | 0.10 |

Rules include unique supplier and purchase-order keys, currency whitelist EUR/USD/GBP, nonnegative quantities, posting dates, material and supplier references, invoice header-to-line consistency, process-event timestamps, balanced journals, calendar coverage, sales-order statuses, and populated supplier names.

## Data products and KPIs

| Product | Grain | Table |
|---|---|---|
| DP-PROC-SPEND | purchase order item | gold.fact_procurement |
| DP-SUP-PERF | supplier | gold.fact_supplier_performance |
| DP-FIN-PERF | finance fact | gold.fact_finance |
| DP-INV-INT | current balance | gold.inventory_current |
| DP-SALES-PERF | sales order item | gold.fact_sales |
| DP-PROC-EFF | process case | gold.fact_process_performance |

Each product has a YAML and JSON contract in `contracts/`.

| KPI | Formula | Source |
|---|---|---|
| Total revenue | SUM of sales line amounts, cancelled orders excluded | gold.fact_sales |
| Procurement spend | SUM of purchase order item amounts in EUR | gold.fact_procurement |
| Gross profit | Revenue minus standard cost | gold.fact_sales |
| Gross margin | Gross profit / revenue | gold.fact_sales |
| Inventory value | SUM of current on-hand value | gold.inventory_current |
| Open purchase orders | COUNT of status Open | silver.purchase_orders |
| Supplier on-time delivery | AVG of on_time_flag on received items | gold.fact_procurement |
| Overdue invoices | Open supplier invoices past due | silver.supplier_invoices |
| Data quality score | Weighted pass rate of the six dimensions | quality.results |

The same registry feeds the executive page, the API, and the assistant. Definitions are in [`docs/data_dictionary/kpi_dictionary.md`](docs/data_dictionary/kpi_dictionary.md).

## Machine learning

Labels used for evaluation are stored under `data/evaluation` and are excluded from training features. Metrics below are the saved small-profile evaluation.

### Supplier delivery risk

Target: late delivery versus the promised date. Split: temporal 75/25. Train 365, test 122, positive rate 0.557.

| Model | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|
| Logistic regression with scaling | 0.632 | 0.632 | 0.632 | 0.635 | 0.704 |
| Random forest, 80 trees, depth 8 | 0.584 | 0.662 | 0.621 | 0.585 | 0.669 |

Confusion matrix for logistic regression: true negative 29, false positive 25, false negative 25, true positive 43.

### Invoice anomaly review

Rules plus Isolation Forest, scored against 253 labeled invoices and 14 positive labels.

| Precision | Recall | F1 |
|---:|---:|---:|
| 0.212 | 1.000 | 0.350 |

Recall is complete against the synthetic labels. Precision is low because the rules flag a wider review queue than the 14 planted labels. These alerts are review indicators.

### Procurement spend forecast

Chronological holdout: 23 training months and 8 test months. Target: monthly procurement spend in EUR.

| Model | MAE | RMSE | WAPE |
|---|---:|---:|---:|
| Naive seasonal | 13,703.80 | 17,707.58 | 0.662 |
| Seasonal regression | 10,568.66 | 13,318.61 | 0.511 |

Model cards: [`docs/model_cards/`](docs/model_cards/).

## Application map

| Page | Question it answers |
|---|---|
| Executive Overview | Are revenue, spend, margin, delivery, inventory, and quality in range? |
| Procurement | Where is spend, and which orders are open or late? |
| Suppliers | Which suppliers miss promises or carry quality incidents? |
| Finance | How do revenue, margin, aging, and budget variance look? |
| Sales | Which customers, locations, and categories drive sales? |
| Inventory | What is on hand, and where is stock moving? |
| Process Mining | Which P2P and O2C paths, bottlenecks, and SLA breaches appear? |
| AI Risk Center | What did the three models actually score? |
| Data Governance | Which rules failed, what was quarantined, and which products exist? |
| Business Assistant | What is an approved answer to a known business question? |
| System Information | Architecture, stack, SAP framing, and limitations |

The assistant accepts approved intents. It rejects administrative SQL keywords and does not execute arbitrary SQL.

## API

Local base URL: `http://127.0.0.1:8000`. Interactive docs: `http://127.0.0.1:8000/docs`.

| Method | Path |
|---|---|
| GET | `/health` |
| GET | `/api/v1/kpis` |
| GET | `/api/v1/procurement/summary` |
| GET | `/api/v1/procurement/orders` |
| GET | `/api/v1/suppliers` |
| GET | `/api/v1/suppliers/{supplier_id}` |
| GET | `/api/v1/suppliers/{supplier_id}/risk` |
| GET | `/api/v1/finance/summary` |
| GET | `/api/v1/finance/budget-variance` |
| GET | `/api/v1/sales/summary` |
| GET | `/api/v1/inventory/summary` |
| GET | `/api/v1/invoices/matching` |
| GET | `/api/v1/processes/variants` |
| GET | `/api/v1/processes/bottlenecks` |
| GET | `/api/v1/data-quality/results` |
| GET | `/api/v1/data-products` |
| GET | `/api/v1/models/metrics` |
| POST | `/api/v1/assistant/query` |

```powershell
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/v1/kpis
curl -X POST http://127.0.0.1:8000/api/v1/assistant/query -H "Content-Type: application/json" -d "{\"question\":\"Which invoices require manual review?\"}"
```

`GET /` has no route. Use `/health` or `/docs`. List endpoints accept `limit` and `offset`. The default page size is 50 and the maximum is 200.

## Install and run

Verified on Windows 11 with Python 3.10.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
pip install -e .
$env:ENTERPRISEIQ_PROFILE = "small"
python -m enterpriseiq.orchestration.pipeline --profile small
streamlit run app.py
```

Dashboard: `http://localhost:8501`.

API, in a second terminal:

```powershell
uvicorn enterpriseiq.api.main:app --host 127.0.0.1 --port 8000
```

Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
python -m enterpriseiq.orchestration.pipeline --profile small
streamlit run app.py
```

dbt, after the pipeline has created the warehouse:

```powershell
cd dbt
dbt run --profiles-dir .
dbt test --profiles-dir .
```

Make targets, when `make` is available: `install`, `pipeline`, `app`, `api`, `test`, `lint`, `dbt`, `coverage`.

Profiles:

```powershell
python -m enterpriseiq.orchestration.pipeline --profile standard
python -m enterpriseiq.orchestration.pipeline --profile large
```

Copy `.env.example` to `.env` only for local overrides. Do not commit `.env`.

## Tests and CI

```powershell
pytest tests --cov=enterpriseiq --cov-report=term-missing
ruff check src tests pages app.py
```

GitHub Actions, on every push and pull request:

1. Check out the repository.
2. Install Python 3.10.
3. Install `requirements-dev.txt` and the package.
4. Run Ruff.
5. Run the small pipeline.
6. Run `dbt run` and `dbt test`.
7. Run Pytest with coverage.
8. Call `/health` through the FastAPI test client.

Generated warehouses, raw extracts, and model binaries are gitignored. CI and Community Cloud rebuild the small profile from the seed.

## Deployment

### Streamlit Community Cloud

1. The GitHub repository must be visible to the Streamlit account that deploys it.
2. Open [share.streamlit.io](https://share.streamlit.io), choose this repository, branch `main`, and main file `app.py`.
3. In Advanced settings, select **Python 3.12**. The version list at deploy time started at 3.11. Community Cloud ignores `runtime.txt`.
4. Deploy. The first boot generates the small profile into `/tmp/enterpriseiq` because the repository mount is read-only.
5. Open the public URL and confirm the executive KPIs render.

Verified deployment: [EnterpriseIQ on Community Cloud](https://intelligent-enterprise-erp-business-data-analytics-platform-kh.streamlit.app/).

### Docker

```bash
docker build -t enterpriseiq .
docker run -p 8501:8501 -p 8000:8000 enterpriseiq
```

The image starts Streamlit. The API is the same service layer and can be started with the uvicorn command above. `ENTERPRISEIQ_PROFILE=small` is set in the image.

### API hosting

Community Cloud serves `app.py`. The FastAPI process is part of the repository and is verified locally and in CI. Hosting it on a second free platform requires that platform’s account. Both surfaces call `PlatformService`.

More steps: [`docs/deployment/deployment_guide.md`](docs/deployment/deployment_guide.md).

## Screenshots

Captured from the running local application on the small profile.

![Executive overview](docs/screenshots/executive_overview.png)

![Procurement](docs/screenshots/procurement.png)

![Finance](docs/screenshots/finance.png)

![Process mining](docs/screenshots/process_mining.png)

![Business assistant](docs/screenshots/assistant.png)

## SAP conceptual mapping

| SAP ecosystem idea | EnterpriseIQ implementation |
|---|---|
| SAP S/4HANA | Synthetic ERP transactions |
| SAP MM | Procurement and material tables |
| SAP SD | Sales and distribution analytics |
| SAP FI/CO | Financial facts and cost centers |
| SAP Ariba | Supplier performance product |
| SAP Datasphere | Semantic KPI layer |
| SAP Business Data Cloud | Governed data products and contracts |
| SAP Analytics Cloud | Executive and functional dashboards |
| SAP Databricks | Medallion pipeline and model training |
| SAP Signavio | P2P and O2C process mining |
| SAP Fiori | Navy and teal enterprise interface |
| SAP OData | Labeled simulation in `src/enterpriseiq/integrations/mock_odata.py` |

A free SAP Business Accelerator Hub sandbox can exist behind a personal SAP ID and API key. No live sandbox call was made, and no key is stored. The investigation note is [`docs/architecture/sap_sandbox_investigation.md`](docs/architecture/sap_sandbox_investigation.md).

## Repository map

```text
app.py                         Streamlit entrypoint
pages/                         Page wrappers
src/enterpriseiq/              Application package
  analytics/                   Domain calculations
  api/                         FastAPI
  assistant/                   Rule-based assistant
  business_rules/              Three-way match
  config/                      Settings and logging
  data_generation/             Synthetic ERP
  data_products/               Catalog and contracts
  database/                    DuckDB and DDL
  ingestion/                   Bronze
  integrations/                Simulated OData
  machine_learning/            Training and evaluation
  orchestration/               Pipeline and startup
  process_mining/              P2P and O2C
  quality/                     Rules and score
  semantic/                    KPI registry
  services/                    Shared service layer
  transformations/             Silver and Gold
  ui/                          Theme, layout, pages
dbt/                           dbt project
contracts/                     Data-product contracts
configs/                       Settings and profiles
docs/                          Architecture, KPIs, model cards, deployment
tests/                         Unit, integration, API, and UI tests
.github/workflows/ci.yml       Continuous integration
```

Further reading:

- [Business requirements](docs/business_processes/business_requirements.md)
- [Functional requirements](docs/business_processes/functional_requirements.md)
- [Data dictionary](docs/data_dictionary/data_dictionary.md)
- [Governance guide](docs/data_governance/data_governance_guide.md)
- [API documentation](docs/api/api_documentation.md)
- [Testing report](docs/architecture/testing_report.md)
- [Portfolio notes](docs/career/portfolio_deliverables.md)

## Limitations

- Operational data is synthetic and reproducible from seed 42.
- The ledger is an educational simulation. Journals are balanced by document. This is not statutory accounting.
- Demonstration roles are interface views.
- The assistant is a rules engine.
- The OData integration is a labeled simulation.
- Model scores describe this synthetic dataset.
- Community Cloud storage is ephemeral. A restart regenerates the same small profile.
- The standard and large profiles are implemented and were not the source of the numbers in this README.

## Author

Portfolio project by AlissaWissalMezghiche, prepared for junior data engineering, business intelligence, ERP, and SAP analytics roles in the Rhine-Neckar region.

## License

MIT. See [LICENSE](LICENSE).
