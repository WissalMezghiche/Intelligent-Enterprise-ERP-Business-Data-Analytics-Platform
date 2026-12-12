# EnterpriseIQ — Project State

**Last updated:** 2026-12-12  
**Current phase:** Complete for local verification  
**Overall status:** Core platform implemented and verified locally. Public deployment is not claimed.

## Verified

- Small-profile pipeline completed in 11.63 seconds.
- Bronze, Silver, Gold, quality, matching, process mining, models, and data products were created.
- dbt run: 10 models OK. dbt test: 5 passed.
- Pytest: 57 passed. Coverage measured at 89% on the coverage run.
- Ruff passed.
- FastAPI health and KPI endpoints returned computed data.
- Streamlit pages for executive, procurement, finance, process mining, and the assistant rendered in the browser.
- Screenshots saved in `docs/screenshots/`.
- No secrets committed.
- SAP integration is a labeled mock. No live SAP call was made.

## Not claimed

- Streamlit Community Cloud deployment.
- Genuine SAP S/4HANA, Datasphere, Analytics Cloud, or Business Data Cloud integration.
- Standard or large profile benchmark. Those profiles are configured and were not the verified run.

## Owner actions for public deployment

1. Create or use a GitHub account and push this repository.
2. Sign in to Streamlit Community Cloud.
3. Deploy `app.py` with `ENTERPRISEIQ_PROFILE=small`.
4. Verify the public URL before adding it to the README.

## Optional SAP sandbox

A free SAP Business Accelerator Hub sandbox appears to require a free SAP ID and an API key. It was not authenticated or tested. Steps are documented in `docs/architecture/sap_sandbox_investigation.md`.
