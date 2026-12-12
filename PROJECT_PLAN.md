# EnterpriseIQ — Project Plan

**Project:** EnterpriseIQ — Intelligent Enterprise ERP & Business Data Analytics Platform  
**Company scenario:** RheinWorks Industrial Group (synthetic)  
**Plan date:** 2026-12-12  
**Status:** Phase 0 complete; implementation in progress

---

## 1. Purpose

Build a complete, locally runnable enterprise analytics platform that transforms synthetic ERP transactions into governed data products, KPIs, process insights, explainable ML risk scores, and executive dashboards.

The platform is a portfolio system for junior Data Engineering, BI, SAP Analytics, ERP, and AI roles in the Rhine-Neckar region. It uses SAP concepts as architectural inspiration only. No genuine SAP system is claimed unless a free sandbox is actually accessed and tested.

---

## 2. Environment audit (Phase 0)

| Item | Finding |
|---|---|
| Workspace | Empty project directory; no existing source, git repo, or generated data |
| OS | Windows 11 Professional 64-bit (10.0.26300) |
| Machine | Dell Latitude 5330 |
| CPU | 12th Gen Intel Core i5-1245U, 10 cores / 12 logical processors |
| RAM | 15.69 GB total; ~5.68 GB free at audit time |
| Disk | C: 475.7 GB total, 181.7 GB free |
| Python | 3.10.0 (only working interpreter on PATH). Folders named Python312/Python313 exist but contain no `python.exe` |
| Git | 2.43.0.windows.1 |
| Docker | 29.10.1 available; remains optional |
| Node | v24.12.0 (not required) |
| Preinstalled Python packages | pandas, pyarrow, streamlit, fastapi, scikit-learn, plotly, pydantic, uvicorn, joblib, networkx, PyYAML, httpx |
| Missing packages | duckdb, dbt, pm4py, pandera, pytest, ruff, lightgbm |

### Constraint implications

- Python 3.10 is the implementation target. The brief allows a compatible supported version.
- Conservative memory use is required: DuckDB SQL, Parquet, pagination, and profile-based dataset sizes.
- Standard profile is sized for a 16 GB laptop. Large profile is optional and documented as a scalability experiment.
- No paid APIs, SAP licenses, GPU, Spark, or Kubernetes.
- Docker remains optional.
- Internet is required only to install dependencies. After that, the application runs offline.

---

## 3. Architecture decision

A single-process modular monolith is used:

1. Synthetic ERP generator writes immutable raw files.
2. Ingestion copies raw files into Bronze Parquet with batch metadata.
3. Silver validation standardizes types, currencies, and identifiers, and quarantines invalid rows.
4. Gold star schemas and KPI tables are built with DuckDB SQL and dbt-duckdb models.
5. A shared Python service layer serves both Streamlit and FastAPI.
6. Streamlit is the primary UI. FastAPI is independently runnable.
7. Streamlit Community Cloud can call the service layer directly and does not depend on a second hosted backend.

Default analytical store: DuckDB + Parquet. PostgreSQL is an optional profile only.

---

## 4. Dataset profiles

| Profile | Purpose | Approximate targets |
|---|---|---|
| small | CI, tests, Streamlit Cloud first boot | 40 suppliers, 60 customers, 80 materials, 250 POs, 350 SOs |
| standard | Local portfolio demonstration | 250 suppliers, 500 customers, 1,000 materials, up to 10,000 POs / 15,000 SOs if runtime and memory remain acceptable |
| large | Optional scalability experiment | ~2× standard |

Exact generated row counts will be measured after generation and recorded in `PROJECT_STATE.md` and the benchmark report. Targets are not treated as measured results.

Random seed: `42`. Currency: EUR primary, USD/GBP optional. Locations: Mannheim, Walldorf, Stuttgart, Karlsruhe, Rotterdam, Lyon.

---

## 5. Implementation phases

| Phase | Scope | Exit criteria |
|---|---|---|
| 0 | Environment audit, plan, tasks, state | This document, `TASKS.md`, `PROJECT_STATE.md` |
| 1 | Repository, config, dependencies, logging, structure | Package imports; config loads; git initialized |
| 2 | Schema, data dictionary, synthetic generator | Reproducible small dataset with relationships and anomaly labels |
| 3 | Bronze / Silver / Gold, dbt, quality | Pipeline completes; invalid rows quarantined; financial checks run |
| 4 | KPI registry, analytics services, data products | Six governed data products with contracts |
| 5 | Three-way matching and process mining | Match classifications and PM4Py metrics computed |
| 6 | ML models A/B/C | Artifacts, metrics, and model cards saved from actual evaluation |
| 7 | FastAPI | Documented endpoints return real service-layer data |
| 8 | Streamlit UI | All ten modules render meaningful data |
| 9 | Governance, lineage, security controls | Catalog, quality dashboard, read-only assistant |
| 10 | Tests, coverage, benchmarks | Tests executed; actual coverage and timings recorded |
| 11 | Documentation and screenshots | Docs written; screenshots captured from the running app |
| 12 | CI/CD and deployment prep | GitHub Actions workflow; local run verified; Streamlit Cloud steps documented |
| 13 | Career deliverables | CV/LinkedIn/interview materials based only on verified features |

---

## 6. Acceptance criteria (definition of done)

The project is complete only when all of the following have been implemented **and verified**:

- Application launches locally.
- Synthetic ERP data is reproducible from a fixed seed.
- Bronze, Silver, and Gold layers execute.
- dbt transformations execute, or a documented blocker is recorded if dbt cannot run on this machine.
- Financial calculations reconcile to source transactions within documented rounding rules.
- All ten functional modules display computed data.
- Three-way matching classifies invoices and explains failures.
- Process mining produces computed DFG, variants, bottlenecks, and conformance results.
- ML models are trained and evaluated; displayed metrics come from those evaluations.
- Business assistant answers supported questions via approved templates.
- FastAPI endpoints respond with validated schemas.
- Data quality checks and the data product catalog work.
- Critical automated tests pass; coverage is measured, not invented.
- Documentation is complete.
- Deployment instructions are reproducible.
- No secrets are committed.
- SAP simulations are labeled as simulations.
- Limitations are documented honestly.

---

## 7. Risk controls

| Risk | Mitigation |
|---|---|
| RAM pressure on 16 GB laptop | DuckDB aggregations, Parquet, small profile for CI, query cache, pagination |
| Python 3.10 package compatibility | Pin versions that support 3.10; avoid 3.11-only syntax |
| dbt-duckdb install or runtime issues | Keep a Python/DuckDB gold builder as the runtime path; dbt remains the documented transformation project |
| PM4Py weight | Use PM4Py for discovery/conformance; NetworkX/Plotly for lightweight graphs if Graphviz is absent |
| Streamlit Cloud cold start | Deterministic small-profile regeneration and cached artifacts |
| Over-claiming SAP | Explicit four-way distinction: implemented tech, open-source SAP-inspired concepts, optional genuine SAP, future extensions |
| Fabricated metrics | Benchmarks, coverage, and model scores are written only after measurement |

---

## 8. Out of scope for the core delivery

- Genuine SAP S/4HANA, Datasphere, Analytics Cloud, or Business Data Cloud integration unless a free no-card sandbox is actually reachable.
- Production authentication, legally compliant accounting, or fraud confirmation.
- Paid LLM APIs.
- Mandatory Docker, Spark, or Kubernetes.

---

## 9. Continuation rule

If implementation is interrupted, resume from the first incomplete item in `TASKS.md` and the latest status in `PROJECT_STATE.md`.
