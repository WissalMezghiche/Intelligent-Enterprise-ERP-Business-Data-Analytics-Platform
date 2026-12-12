# Portfolio and Career Deliverables

These statements describe only features that were implemented and verified in this repository.

## CV-ready project description

Designed and implemented EnterpriseIQ, a local enterprise analytics platform for a synthetic German manufacturer. Built a reproducible ERP data pipeline on DuckDB and Parquet, governed data products, three-way invoice matching, PM4Py process mining, explainable scikit-learn models, a FastAPI service, and a Streamlit control tower.

## CV bullet points

- Built a deterministic Purchase-to-Pay and Order-to-Cash analytics pipeline with Bronze, Silver, and Gold layers, dbt tests, and quarantined data-quality exceptions.
- Implemented three-way invoice matching, supplier scorecards, and PM4Py process-mining metrics for a synthetic multi-site manufacturer.
- Delivered FastAPI and Streamlit interfaces over a shared service layer, with evaluated machine-learning baselines for delivery risk, invoice anomalies, and spend forecasting.

## ATS keywords

Python, SQL, DuckDB, dbt, ETL, data modeling, star schema, data quality, data governance, KPI, business intelligence, Streamlit, FastAPI, scikit-learn, process mining, PM4Py, purchase-to-pay, order-to-cash, invoice matching, ERP analytics, SAP conceptual knowledge, Parquet, pytest.

## LinkedIn project description

EnterpriseIQ is a portfolio analytics platform for RheinWorks Industrial Group, a fictional manufacturer operating in Germany, the Netherlands, and France. It turns synthetic ERP transactions into governed KPIs, procurement and finance dashboards, process-mining findings, and explainable risk indicators. The stack is Python, DuckDB, dbt, FastAPI, Streamlit, scikit-learn, and PM4Py. SAP concepts are used as architectural inspiration only.

## GitHub repository description

Local enterprise analytics platform: synthetic ERP data, DuckDB medallion pipeline, dbt, three-way matching, process mining, and Streamlit/FastAPI dashboards.

## Technical interview guide

Be ready to explain:

- Why DuckDB and Parquet were chosen for a laptop-scale warehouse.
- How Silver quarantine differs from deleting bad records.
- Why current inventory is calculated from movements, not from summed snapshots.
- How temporal splitting prevents leakage in the delivery-risk model.
- Why the assistant uses approved templates instead of arbitrary SQL.
- Which SAP concepts are simulated and which technologies are actually implemented.

## Business interview guide

Be ready to explain:

- Purchase-to-Pay and Order-to-Cash steps and the exceptions that matter: late delivery, duplicate invoices, quantity and price mismatches, missing goods receipts.
- Why on-time delivery, spend concentration, gross margin, and budget variance are decision-support metrics.
- Why alerts are review indicators, not confirmed fraud.
- Why the financial module is an educational simulation, not a statutory ledger.

## Three-minute demonstration script

1. Open the Executive Control Tower and show revenue, spend, margin, inventory, and the data-quality score.
2. Open Procurement and show spend by location and the Pareto chart.
3. Open Process Mining and show the P2P directly-follows chart and bottleneck.
4. Open the Business Assistant and ask for procurement spend.
5. State that all data is synthetic and that SAP alignment is conceptual.

## Five-minute technical presentation script

1. State the business problem: fragmented P2P, O2C, inventory, and finance data.
2. Walk the architecture: generator, Bronze, Silver, Gold, services, Streamlit, FastAPI.
3. Show one data-quality failure that was quarantined.
4. Show three-way match statuses.
5. Show one model card and the temporal evaluation method.
6. Close with limitations: synthetic data, no production authentication, no genuine SAP system.

## German-market positioning

Position the project for junior Data Engineer, BI Engineer, Data Analyst, and SAP Analytics trainee roles in Mannheim, Walldorf, Heidelberg, Karlsruhe, and Ludwigshafen. Emphasize ERP process knowledge, SQL modeling, data quality, and the ability to explain SAP-inspired architecture without claiming SAP certification or a live SAP integration.
