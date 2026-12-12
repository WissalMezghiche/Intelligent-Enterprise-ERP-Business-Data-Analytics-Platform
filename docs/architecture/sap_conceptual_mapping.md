# SAP Conceptual Mapping

EnterpriseIQ is not affiliated with, endorsed by, or certified by SAP. SAP product names are used only to describe architectural inspiration.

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

## Distinction of implementation types

1. **Genuinely implemented technologies:** Python, SQL, DuckDB, Parquet, Pandas, dbt Core, FastAPI, Streamlit, Plotly, scikit-learn, PM4Py, Pytest, GitHub Actions.
2. **SAP concepts reproduced with open-source technology:** medallion modeling, data products, Fiori-inspired UX, process mining, procurement and finance analytics.
3. **Optional genuine SAP integrations:** only if a free sandbox is actually reachable without payment or a mandatory credit card. None is claimed unless tested.
4. **Future enterprise extensions:** real SAP OData, Datasphere spaces, SAC live models, and production identity management.

The mock OData service in `enterpriseiq.integrations.mock_odata` is a simulation and is labeled as such.
