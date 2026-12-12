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

1. Push this repository to GitHub using the project owner's account.
2. Sign in to Streamlit Community Cloud with that account.
3. Create an app from the repository.
4. Set the main file to `app.py`.
5. Optionally set `ENTERPRISEIQ_PROFILE=small` for faster first boot.
6. Deploy.

The application generates deterministic demonstration data on first initialization if the warehouse is missing.

Public deployment cannot be completed by the engineering agent without the owner's GitHub and Streamlit account authorization. No live URL is claimed until it is verified.

## Docker (optional)

```bash
docker build -t enterpriseiq .
docker run -p 8501:8501 enterpriseiq
```
