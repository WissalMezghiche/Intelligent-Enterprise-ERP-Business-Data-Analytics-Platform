"""Process mining for Purchase-to-Pay and Order-to-Cash using PM4Py and pandas."""

from __future__ import annotations

from typing import Any

import pandas as pd

from enterpriseiq.config.logging import get_logger
from enterpriseiq.config.settings import get_settings
from enterpriseiq.data_generation.constants import O2C_ACTIVITIES, P2P_ACTIVITIES
from enterpriseiq.database.connection import get_connection, query_df

logger = get_logger(__name__)

P2P_REFERENCE = P2P_ACTIVITIES
O2C_REFERENCE = O2C_ACTIVITIES


def load_event_log(process_type: str | None = None) -> pd.DataFrame:
    sql = """
        SELECT
            case_id,
            activity,
            timestamp,
            resource,
            department,
            business_location,
            transaction_value,
            process_type
        FROM silver.process_events
        WHERE timestamp IS NOT NULL
    """
    df = query_df(sql, read_only=True)
    if process_type:
        df = df[df["process_type"] == process_type].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values(["case_id", "timestamp"])


def directly_follows(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for case_id, group in df.groupby("case_id"):
        activities = group.sort_values("timestamp")["activity"].tolist()
        timestamps = group.sort_values("timestamp")["timestamp"].tolist()
        for i in range(len(activities) - 1):
            duration_hours = (timestamps[i + 1] - timestamps[i]).total_seconds() / 3600.0
            rows.append(
                {
                    "source": activities[i],
                    "target": activities[i + 1],
                    "case_id": case_id,
                    "duration_hours": duration_hours,
                }
            )
    if not rows:
        return pd.DataFrame(columns=["source", "target", "frequency", "avg_duration_hours"])
    edges = pd.DataFrame(rows)
    return (
        edges.groupby(["source", "target"], as_index=False)
        .agg(frequency=("case_id", "count"), avg_duration_hours=("duration_hours", "mean"))
        .sort_values("frequency", ascending=False)
    )


def process_variants(df: pd.DataFrame) -> pd.DataFrame:
    variants = (
        df.sort_values(["case_id", "timestamp"])
        .groupby("case_id")["activity"]
        .apply(lambda s: " > ".join(s.tolist()))
        .reset_index(name="variant")
    )
    summary = variants.groupby("variant", as_index=False).agg(case_count=("case_id", "count"))
    summary["share"] = summary["case_count"] / summary["case_count"].sum()
    return summary.sort_values("case_count", ascending=False)


def activity_frequency(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("activity", as_index=False)
        .agg(frequency=("event_id" if "event_id" in df.columns else "case_id", "count"))
        .sort_values("frequency", ascending=False)
    )


def throughput_and_waiting(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for case_id, group in df.groupby("case_id"):
        ordered = group.sort_values("timestamp")
        start = ordered["timestamp"].iloc[0]
        end = ordered["timestamp"].iloc[-1]
        throughput_days = (end - start).total_seconds() / 86400.0
        waits = ordered["timestamp"].diff().dt.total_seconds().fillna(0) / 3600.0
        rows.append(
            {
                "case_id": case_id,
                "process_type": ordered["process_type"].iloc[0],
                "business_location": ordered["business_location"].iloc[0],
                "throughput_days": throughput_days,
                "waiting_hours": float(waits.sum()),
                "event_count": int(len(ordered)),
                "rework_flag": int(ordered["activity"].duplicated().any()),
            }
        )
    return pd.DataFrame(rows)


def detect_deviations(df: pd.DataFrame, process_type: str) -> pd.DataFrame:
    findings = []
    reference = P2P_REFERENCE if process_type == "P2P" else O2C_REFERENCE
    for case_id, group in df.groupby("case_id"):
        ordered = group.sort_values("timestamp")
        activities = ordered["activity"].tolist()
        timestamps = dict(zip(ordered["activity"], ordered["timestamp"], strict=False))
        if process_type == "P2P":
            if "Supplier Invoice Received" in activities and "Goods Receipt Posted" not in activities:
                findings.append({"case_id": case_id, "deviation": "Invoice before goods receipt", "severity": "High"})
            elif (
                "Supplier Invoice Received" in timestamps
                and "Goods Receipt Posted" in timestamps
                and timestamps["Supplier Invoice Received"] < timestamps["Goods Receipt Posted"]
            ):
                findings.append({"case_id": case_id, "deviation": "Invoice before goods receipt", "severity": "High"})
            if activities.count("Purchase Requisition Approved") > 1:
                findings.append({"case_id": case_id, "deviation": "Repeated approval", "severity": "Medium"})
            if "Purchase Order Created" in activities and "Purchase Requisition Approved" not in activities:
                findings.append({"case_id": case_id, "deviation": "Missing purchase order approval", "severity": "High"})
            if (
                "Supplier Payment Posted" in activities
                and "Invoice Approved" not in activities
            ):
                findings.append({"case_id": case_id, "deviation": "Payment before approval", "severity": "High"})
            if (
                "Three-Way Match Completed" in timestamps
                and "Supplier Invoice Received" in timestamps
                and (timestamps["Three-Way Match Completed"] - timestamps["Supplier Invoice Received"]).days > 7
            ):
                findings.append({"case_id": case_id, "deviation": "Delayed invoice matching", "severity": "Medium"})
        if any(activities.count(act) > 1 for act in set(activities)):
            findings.append({"case_id": case_id, "deviation": "Unexpected process loop", "severity": "Low"})
        missing = [act for act in reference if act not in activities]
        if missing and process_type == "P2P" and "Supplier Payment Posted" in activities:
            findings.append(
                {
                    "case_id": case_id,
                    "deviation": "Incomplete reference path: " + ", ".join(missing[:3]),
                    "severity": "Medium",
                }
            )
    return pd.DataFrame(findings)


def sla_violations(perf: pd.DataFrame) -> pd.DataFrame:
    settings = get_settings()
    df = perf.copy()
    df["sla_days"] = df["process_type"].map({"P2P": settings.p2p_sla_days, "O2C": settings.o2c_sla_days})
    df["sla_violation"] = df["throughput_days"] > df["sla_days"]
    return df


def location_comparison(perf: pd.DataFrame) -> pd.DataFrame:
    return (
        perf.groupby(["process_type", "business_location"], as_index=False)
        .agg(
            cases=("case_id", "count"),
            avg_throughput_days=("throughput_days", "mean"),
            median_throughput_days=("throughput_days", "median"),
            rework_rate=("rework_flag", "mean"),
            sla_violation_rate=("sla_violation", "mean"),
        )
        .sort_values(["process_type", "avg_throughput_days"], ascending=[True, False])
    )


def bottlenecks(dfg: pd.DataFrame) -> pd.DataFrame:
    if dfg.empty:
        return dfg
    ranked = dfg.copy()
    ranked["bottleneck_score"] = ranked["avg_duration_hours"] * ranked["frequency"]
    return ranked.sort_values("bottleneck_score", ascending=False)


def recommendations(p2p_perf: pd.DataFrame, deviations: pd.DataFrame, bottleneck_df: pd.DataFrame) -> list[str]:
    recs = []
    if not p2p_perf.empty:
        sla_rate = float(p2p_perf["sla_violation"].mean())
        recs.append(
            f"P2P SLA violation rate is {sla_rate:.1%} based on computed case throughput versus the configured SLA."
        )
        recs.append(
            f"Average P2P throughput is {p2p_perf['throughput_days'].mean():.1f} days across {len(p2p_perf)} completed or partial cases."
        )
    if not deviations.empty:
        top = deviations["deviation"].value_counts().head(3)
        for name, count in top.items():
            recs.append(f"Deviation '{name}' occurred in {int(count)} cases and should be reviewed by process owners.")
    if not bottleneck_df.empty:
        top_edge = bottleneck_df.iloc[0]
        recs.append(
            f"The highest bottleneck score is {top_edge['source']} -> {top_edge['target']} "
            f"with average waiting {top_edge['avg_duration_hours']:.1f} hours."
        )
    recs.append("Recommendations are decision-support observations derived from computed event-log metrics.")
    return recs


def _pm4py_discovery(df: pd.DataFrame) -> dict[str, Any]:
    try:
        import pm4py

        log = df.rename(
            columns={
                "case_id": "case:concept:name",
                "activity": "concept:name",
                "timestamp": "time:timestamp",
            }
        )
        dfg, start, end = pm4py.discover_dfg(log)
        return {
            "engine": "pm4py",
            "dfg_edges": len(dfg),
            "start_activities": dict(start),
            "end_activities": dict(end),
        }
    except Exception as exc:  # pragma: no cover - fallback path
        logger.warning("PM4Py discovery fallback: %s", exc)
        return {"engine": "pandas", "dfg_edges": 0, "start_activities": {}, "end_activities": {}}


def run_process_mining() -> dict[str, Any]:
    p2p = load_event_log("P2P")
    o2c = load_event_log("O2C")
    p2p_dfg = directly_follows(p2p)
    o2c_dfg = directly_follows(o2c)
    p2p_variants = process_variants(p2p)
    o2c_variants = process_variants(o2c)
    p2p_perf = sla_violations(throughput_and_waiting(p2p))
    o2c_perf = sla_violations(throughput_and_waiting(o2c))
    p2p_dev = detect_deviations(p2p, "P2P")
    o2c_dev = detect_deviations(o2c, "O2C")
    p2p_bottlenecks = bottlenecks(p2p_dfg)
    o2c_bottlenecks = bottlenecks(o2c_dfg)
    location_perf = location_comparison(pd.concat([p2p_perf, o2c_perf], ignore_index=True))
    recs = recommendations(p2p_perf, p2p_dev, p2p_bottlenecks)
    discovery = {"p2p": _pm4py_discovery(p2p), "o2c": _pm4py_discovery(o2c)}

    with get_connection(read_only=False) as conn:
        for name, frame in {
            "p2p_dfg": p2p_dfg,
            "o2c_dfg": o2c_dfg,
            "p2p_variants": p2p_variants,
            "o2c_variants": o2c_variants,
            "p2p_performance": p2p_perf,
            "o2c_performance": o2c_perf,
            "p2p_deviations": p2p_dev,
            "o2c_deviations": o2c_dev,
            "p2p_bottlenecks": p2p_bottlenecks,
            "o2c_bottlenecks": o2c_bottlenecks,
            "process_location_performance": location_perf,
        }.items():
            conn.register("tmp_df", frame if not frame.empty else pd.DataFrame({"empty": []}))
            conn.execute(f"CREATE OR REPLACE TABLE gold.{name} AS SELECT * FROM tmp_df")
            conn.unregister("tmp_df")

    return {
        "p2p_cases": int(p2p["case_id"].nunique()) if not p2p.empty else 0,
        "o2c_cases": int(o2c["case_id"].nunique()) if not o2c.empty else 0,
        "p2p_variants": int(len(p2p_variants)),
        "o2c_variants": int(len(o2c_variants)),
        "recommendations": recs,
        "discovery": discovery,
        "p2p_avg_throughput_days": float(p2p_perf["throughput_days"].mean()) if not p2p_perf.empty else None,
        "o2c_avg_throughput_days": float(o2c_perf["throughput_days"].mean()) if not o2c_perf.empty else None,
    }
