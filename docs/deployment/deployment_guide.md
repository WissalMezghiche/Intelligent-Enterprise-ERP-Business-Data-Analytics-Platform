# Deployment Guide

## Local Windows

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

Optional API:

```powershell
uvicorn enterpriseiq.api.main:app --host 127.0.0.1 --port 8000
```

## Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
pip install -e .
python -m enterpriseiq.orchestration.pipeline --profile small
streamlit run app.py
```

## Streamlit Community Cloud

1. Push `main` to GitHub. The repository must be visible to the Streamlit account.
2. Sign in at https://share.streamlit.io with that GitHub account.
3. Create an app. Repository: `WissalMezghiche/Intelligent-Enterprise-ERP-Business-Data-Analytics-Platform`. Branch: `main`. Main file: `app.py`.
4. Open Advanced settings and select Python 3.12. Community Cloud ignores `runtime.txt`. Python 3.10 was not offered when this app was deployed.
5. Deploy and wait for the first boot. The app generates the small profile when the warehouse is missing.
6. On Community Cloud the git checkout is read-only. The app writes DuckDB, extracts, and model files under `/tmp/enterpriseiq`.
7. Open the public URL and confirm the executive page renders.

Verified URL: https://intelligent-enterprise-erp-business-data-analytics-platform-kh.streamlit.app/

The first verified cloud boot used Python 3.12.16. Python 3.10 was not in the Community Cloud version list. The small profile completed in 8.56 seconds and the executive KPIs matched the local small-profile figures.

`requirements.txt` is the Cloud dependency file. dbt stays in `requirements-dbt.txt` and is used by CI, not by the dashboard boot.

## Docker (optional)

```bash
docker build -t enterpriseiq .
docker run -p 8501:8501 enterpriseiq
```
