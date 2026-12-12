"""Train and evaluate the three EnterpriseIQ machine learning use cases."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.database.connection import get_connection, query_df

logger = get_logger(__name__)


def _models_dir() -> Path:
    settings = get_settings()
    path = settings.resolve(settings.models_dir) / "artifacts"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _safe_auc(y_true, y_score) -> float | None:
    if len(np.unique(y_true)) < 2:
        return None
    return float(roc_auc_score(y_true, y_score))


def _safe_ap(y_true, y_score) -> float | None:
    if len(np.unique(y_true)) < 2:
        return None
    return float(average_precision_score(y_true, y_score))


def train_supplier_delivery_risk() -> dict[str, Any]:
    settings = get_settings()
    df = query_df(
        """
        SELECT
            fp.purchase_order_id,
            fp.supplier_id,
            fp.material_id,
            fp.location_id,
            fp.order_date,
            fp.line_amount_eur,
            fp.quantity_ordered,
            fp.on_time_flag,
            fp.actual_lead_time_days,
            s.reliability_score,
            s.lead_time_days AS supplier_lead_time,
            s.country_code,
            m.category_id,
            COALESCE(sp.on_time_delivery_rate, s.reliability_score) AS hist_otd,
            COALESCE(sp.avg_lead_time_days, s.lead_time_days) AS hist_lead_time,
            COALESCE(sp.quality_incident_count, 0) AS hist_defects
        FROM gold.fact_procurement fp
        JOIN gold.dim_supplier s ON fp.supplier_id = s.supplier_id
        JOIN gold.dim_material m ON fp.material_id = m.material_id
        LEFT JOIN gold.fact_supplier_performance sp ON fp.supplier_id = sp.supplier_id
        WHERE fp.actual_lead_time_days IS NOT NULL
        """,
        read_only=True,
    )
    if df.empty:
        raise RuntimeError("No procurement rows available for delivery-risk training.")

    df["order_date"] = pd.to_datetime(df["order_date"])
    df["month"] = df["order_date"].dt.month
    df["late_flag"] = (df["on_time_flag"] == 0).astype(int)
    df = df.sort_values("order_date")
    split_idx = int(len(df) * (1 - 0.25))
    train = df.iloc[:split_idx].copy()
    test = df.iloc[split_idx:].copy()

    feature_cols_num = [
        "hist_otd",
        "hist_lead_time",
        "line_amount_eur",
        "quantity_ordered",
        "supplier_lead_time",
        "hist_defects",
        "month",
        "reliability_score",
    ]
    cat_cols = ["category_id", "country_code", "location_id"]
    encoder = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    encoder.fit(train[cat_cols])

    def matrix(frame: pd.DataFrame) -> np.ndarray:
        numeric = frame[feature_cols_num].fillna(0).to_numpy(dtype=float)
        cats = encoder.transform(frame[cat_cols])
        return np.hstack([numeric, cats])

    x_train, y_train = matrix(train), train["late_flag"].to_numpy()
    x_test, y_test = matrix(test), test["late_flag"].to_numpy()

    baseline = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=settings.ml_random_state),
    )
    forest = RandomForestClassifier(
        n_estimators=80,
        max_depth=8,
        random_state=settings.ml_random_state,
        n_jobs=1,
    )
    baseline.fit(x_train, y_train)
    forest.fit(x_train, y_train)

    def evaluate(model, name: str) -> dict[str, Any]:
        proba = model.predict_proba(x_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        cm = confusion_matrix(y_test, pred).tolist()
        return {
            "model": name,
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "f1": float(f1_score(y_test, pred, zero_division=0)),
            "roc_auc": _safe_auc(y_test, proba),
            "pr_auc": _safe_ap(y_test, proba),
            "confusion_matrix": cm,
            "n_train": int(len(train)),
            "n_test": int(len(test)),
            "positive_rate_test": float(y_test.mean()) if len(y_test) else None,
        }

    metrics = {
        "logistic_regression": evaluate(baseline, "logistic_regression"),
        "random_forest": evaluate(forest, "random_forest"),
        "split": "temporal_75_25",
        "target": "late_flag",
        "leakage_controls": "Features use historical supplier rates and order attributes available before delivery.",
    }
    artifact = {
        "encoder": encoder,
        "baseline": baseline,
        "model": forest,
        "feature_cols_num": feature_cols_num,
        "cat_cols": cat_cols,
    }
    path = _models_dir() / "supplier_delivery_risk.joblib"
    joblib.dump(artifact, path)
    importance = pd.DataFrame(
        {
            "feature": feature_cols_num + list(encoder.get_feature_names_out(cat_cols)),
            "importance": forest.feature_importances_,
        }
    ).sort_values("importance", ascending=False)
    importance.to_csv(_models_dir() / "supplier_delivery_risk_importance.csv", index=False)
    return {"artifact_path": str(path), "metrics": metrics, "importance": importance.to_dict("records")}


def train_invoice_anomaly_model() -> dict[str, Any]:
    settings = get_settings()
    invoices = query_df("SELECT * FROM gold.invoice_match_results", read_only=True)
    labels_path = settings.resolve(settings.evaluation_dir) / "anomaly_labels.parquet"
    labels = pd.read_parquet(labels_path) if labels_path.exists() else pd.DataFrame()
    if invoices.empty:
        raise RuntimeError("Invoice matching results are required before anomaly training.")

    features = invoices.copy()
    features["price_gap"] = (features["invoice_unit_price"].fillna(0) - features["po_unit_price"].fillna(0)).abs()
    features["qty_gap"] = (features["invoiced_qty"].fillna(0) - features["received_qty"].fillna(0)).abs()
    features["amount_gap"] = (features["invoice_amount"].fillna(0) - features["po_amount"].fillna(0)).abs()
    features["missing_gr"] = (features["received_qty"].fillna(0) <= 0).astype(int)
    features["rule_flag"] = (~features["status"].isin(["Matched"])).astype(int)
    x = features[["price_gap", "qty_gap", "amount_gap", "missing_gr", "invoice_amount", "ordered_qty"]].fillna(0)
    iso = IsolationForest(n_estimators=80, contamination=0.08, random_state=settings.ml_random_state)
    iso.fit(x)
    scores = -iso.score_samples(x)
    features["anomaly_score"] = scores
    features["iso_flag"] = (iso.predict(x) == -1).astype(int)
    features["combined_flag"] = ((features["rule_flag"] == 1) | (features["iso_flag"] == 1)).astype(int)

    evaluation = {"labeled_rows": 0, "precision": None, "recall": None, "f1": None}
    if not labels.empty:
        invoice_labels = labels[labels["entity_type"] == "supplier_invoice"][["entity_id", "label"]].drop_duplicates()
        merged = features.merge(invoice_labels, left_on="invoice_id", right_on="entity_id", how="left")
        merged["label"] = merged["label"].fillna(0).astype(int)
        y_true = merged["label"].to_numpy()
        y_pred = merged["combined_flag"].to_numpy()
        evaluation = {
            "labeled_rows": int(len(merged)),
            "positive_labels": int(y_true.sum()),
            "precision": float(precision_score(y_true, y_pred, zero_division=0)),
            "recall": float(recall_score(y_true, y_pred, zero_division=0)),
            "f1": float(f1_score(y_true, y_pred, zero_division=0)),
            "note": "Ground-truth labels are stored separately and are not used as training features.",
        }

    path = _models_dir() / "invoice_anomaly.joblib"
    joblib.dump({"model": iso, "feature_columns": list(x.columns)}, path)
    with get_connection(read_only=False) as conn:
        conn.register("anom_df", features)
        conn.execute("CREATE OR REPLACE TABLE ml.invoice_anomaly_scores AS SELECT * FROM anom_df")
        conn.unregister("anom_df")
    return {"artifact_path": str(path), "metrics": evaluation}


def _wape(y_true, y_pred) -> float:
    denom = np.abs(y_true).sum()
    if denom == 0:
        return 0.0
    return float(np.abs(y_true - y_pred).sum() / denom)


def train_financial_forecast() -> dict[str, Any]:
    monthly = query_df(
        """
        SELECT
            DATE_TRUNC('month', order_date) AS month,
            SUM(line_amount_eur) AS spend_eur
        FROM gold.fact_procurement
        GROUP BY 1
        ORDER BY 1
        """,
        read_only=True,
    )
    if len(monthly) < 8:
        raise RuntimeError("Not enough monthly history for forecasting.")
    monthly["month"] = pd.to_datetime(monthly["month"])
    monthly["t"] = np.arange(len(monthly))
    monthly["month_num"] = monthly["month"].dt.month
    split = max(4, int(len(monthly) * 0.75))
    train = monthly.iloc[:split]
    test = monthly.iloc[split:]

    naive_pred = []
    history = train["spend_eur"].tolist()
    for i in range(len(test)):
        if len(history) >= 12:
            naive_pred.append(history[-12])
        else:
            naive_pred.append(history[-1])
        history.append(float(test["spend_eur"].iloc[i]))

    seasonal = LinearRegression()
    x_train = pd.get_dummies(train["month_num"], prefix="m")
    x_test = pd.get_dummies(test["month_num"], prefix="m").reindex(columns=x_train.columns, fill_value=0)
    seasonal.fit(x_train, train["spend_eur"])
    seasonal_pred = seasonal.predict(x_test)

    y_test = test["spend_eur"].to_numpy()
    naive_pred = np.array(naive_pred, dtype=float)
    metrics = {
        "naive_seasonal": {
            "mae": float(mean_absolute_error(y_test, naive_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, naive_pred))),
            "wape": _wape(y_test, naive_pred),
        },
        "seasonal_regression": {
            "mae": float(mean_absolute_error(y_test, seasonal_pred)),
            "rmse": float(np.sqrt(mean_squared_error(y_test, seasonal_pred))),
            "wape": _wape(y_test, seasonal_pred),
        },
        "validation": "chronological_holdout",
        "n_train_months": int(len(train)),
        "n_test_months": int(len(test)),
        "target": "monthly_procurement_spend_eur",
    }
    path = _models_dir() / "financial_forecast.joblib"
    joblib.dump({"model": seasonal, "columns": list(x_train.columns)}, path)
    forecast_frame = test.copy()
    forecast_frame["naive_pred"] = naive_pred
    forecast_frame["seasonal_pred"] = seasonal_pred
    with get_connection(read_only=False) as conn:
        conn.register("fcst_df", forecast_frame)
        conn.execute("CREATE OR REPLACE TABLE ml.spend_forecast AS SELECT * FROM fcst_df")
        conn.unregister("fcst_df")
    return {"artifact_path": str(path), "metrics": metrics}


def train_all_models() -> dict[str, Any]:
    settings = get_settings()
    trained_at = datetime.now(timezone.utc).replace(tzinfo=None)
    results = {
        "supplier_delivery_risk": train_supplier_delivery_risk(),
        "invoice_anomaly": train_invoice_anomaly_model(),
        "financial_forecast": train_financial_forecast(),
    }
    registry_rows = []
    for model_id, payload in results.items():
        registry_rows.append(
            {
                "model_id": model_id,
                "model_name": model_id,
                "version": "1.0.0",
                "trained_at": trained_at,
                "dataset_version": settings.profile,
                "feature_definitions": json.dumps(payload.get("metrics", {})),
                "metrics_json": json.dumps(payload.get("metrics", {})),
                "config_json": json.dumps({"random_state": settings.ml_random_state}),
                "artifact_path": payload.get("artifact_path"),
            }
        )
    registry = pd.DataFrame(registry_rows)
    with get_connection(read_only=False) as conn:
        conn.execute("DELETE FROM ml.model_registry")
        conn.register("reg_df", registry)
        conn.execute("INSERT INTO ml.model_registry SELECT * FROM reg_df")
        conn.unregister("reg_df")
    metrics_path = settings.resolve(settings.reports_dir) / "model_metrics.json"
    metrics_path.write_text(json.dumps({k: v["metrics"] for k, v in results.items()}, indent=2, default=str), encoding="utf-8")
    logger.info("Trained models and wrote metrics to %s", metrics_path)
    return results
