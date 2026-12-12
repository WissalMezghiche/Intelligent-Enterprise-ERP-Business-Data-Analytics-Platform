PYTHON ?= python
PROFILE ?= small

.PHONY: venv install pipeline api app test lint dbt coverage benchmark

venv:
	$(PYTHON) -m venv .venv

install:
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -r requirements-dev.txt
	$(PYTHON) -m pip install -e .

pipeline:
	$(PYTHON) -m enterpriseiq.orchestration.pipeline --profile $(PROFILE)

api:
	$(PYTHON) -m uvicorn enterpriseiq.api.main:app --host 127.0.0.1 --port 8000 --reload

app:
	$(PYTHON) -m streamlit run app.py

test:
	$(PYTHON) -m pytest tests --cov=enterpriseiq --cov-report=term-missing --cov-report=xml:reports/coverage.xml

lint:
	$(PYTHON) -m ruff check src tests pages app.py

dbt:
	cd dbt && dbt deps && dbt run --profiles-dir . && dbt test --profiles-dir .

coverage:
	$(PYTHON) -m pytest tests --cov=enterpriseiq --cov-report=html:reports/htmlcov

benchmark:
	$(PYTHON) scripts/run_benchmarks.py --profile $(PROFILE)
