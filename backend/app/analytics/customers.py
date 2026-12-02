"""Customer analytics nodes: RFM + KMeans segmentation and cohort retention."""

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from backend.app.analytics.helpers import (
    append_log,
    append_warning,
    coerce_numeric,
    get_run_dataframe,
    resolve_col,
    safe_float,
)


def node_customer_segmentation(state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute RFM metrics per customer and cluster with KMeans into named segments."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    cust_col = resolve_col(df, "customer_id", mapping)
    date_col = resolve_col(df, "date", mapping)
    rev_col = resolve_col(df, "revenue", mapping)

    if not cust_col or not rev_col or cust_col not in df.columns:
        return {
            "warnings": append_warning(state, "Customer identifier missing; skipped customer segmentation."),
            "log": append_log(state, "customer_segmentation: skipped (no customer_id column)"),
        }

    work = df.copy()
    work["_cust"] = work[cust_col].astype(str)
    work["_rev"] = coerce_numeric(work[rev_col]).fillna(0.0)

    if date_col and date_col in work.columns:
        work["_dt"] = pd.to_datetime(work[date_col], errors="coerce")
        ref_date = work["_dt"].max()
        if pd.isna(ref_date):
            ref_date = pd.Timestamp.utcnow().tz_localize(None)
        rfm = work.groupby("_cust").agg(
            last_dt=("_dt", "max"),
            frequency=("_rev", "count"),
            monetary=("_rev", "sum"),
        )
        rfm["recency_days"] = (ref_date - rfm["last_dt"]).dt.days.fillna(0).clip(lower=0)
    else:
        rfm = work.groupby("_cust").agg(
            frequency=("_rev", "count"),
            monetary=("_rev", "sum"),
        )
        rfm["recency_days"] = 0.0

    n_customers = int(len(rfm))
    if n_customers < 4:
        return {
            "warnings": append_warning(state, "Fewer than 4 distinct customers; skipped KMeans clustering."),
            "log": append_log(state, f"customer_segmentation: skipped ({n_customers} customers < 4)"),
        }

    k = min(4, max(2, len(rfm[["recency_days", "frequency", "monetary"]].drop_duplicates())))
    X = rfm[["recency_days", "frequency", "monetary"]].astype(float).values
    X_scaled = StandardScaler().fit_transform(X)
    labels = KMeans(n_clusters=k, random_state=0, n_init="auto").fit_predict(X_scaled)
    rfm["cluster"] = labels

    # Rank clusters by composite monetary + frequency - recency score for deterministic labels
    cluster_stats = rfm.groupby("cluster").agg(
        customer_count=("monetary", "count"),
        avg_recency_days=("recency_days", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_monetary=("monetary", "mean"),
        total_revenue=("monetary", "sum"),
    )
    cluster_stats["rank_score"] = (
        cluster_stats["avg_monetary"] * 0.6
        + cluster_stats["avg_frequency"] * 100.0
        - cluster_stats["avg_recency_days"] * 10.0
    )
    cluster_stats = cluster_stats.sort_values("rank_score", ascending=False)

    label_pool = ["Champions", "Loyal Customers", "Potential / Developing", "At Risk / Hibernating"]
    total_rev = max(float(cluster_stats["total_revenue"].sum()), 1e-9)

    segments: List[Dict[str, Any]] = []
    for idx, (_, row) in enumerate(cluster_stats.iterrows()):
        seg_name = label_pool[idx] if idx < len(label_pool) else f"Segment {idx + 1}"
        segments.append({
            "segment": seg_name,
            "customer_count": int(row["customer_count"]),
            "customer_share_pct": round(float(row["customer_count"]) / n_customers * 100.0, 1),
            "avg_recency_days": round(safe_float(row["avg_recency_days"]), 1),
            "avg_frequency": round(safe_float(row["avg_frequency"]), 2),
            "avg_monetary": round(safe_float(row["avg_monetary"]), 2),
            "total_revenue": round(safe_float(row["total_revenue"]), 2),
            "revenue_share_pct": round(safe_float(row["total_revenue"]) / total_rev * 100.0, 1),
        })

    results = dict(state.get("results", {}))
    results["customer_segments"] = {
        "total_customers": n_customers,
        "method": f"RFM + KMeans (k={k})",
        "segments": segments,
    }
    results["kpis"] = {
        **results.get("kpis", {}),
        "total_customers": n_customers,
    }

    return {
        "results": results,
        "log": append_log(
            state,
            f"customer_segmentation: {n_customers} customers grouped into {len(segments)} RFM segments",
        ),
    }


def node_retention(state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute repeat-customer rate, cohort retention matrix, and inactivity churn risk."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    cust_col = resolve_col(df, "customer_id", mapping)
    date_col = resolve_col(df, "date", mapping)

    if not cust_col or not date_col or cust_col not in df.columns or date_col not in df.columns:
        return {
            "warnings": append_warning(state, "Customer ID and date are required for cohort retention; skipped."),
            "log": append_log(state, "retention: skipped (missing customer_id or date)"),
        }

    work = df[[cust_col, date_col]].dropna().copy()
    work["_cust"] = work[cust_col].astype(str)
    work["_dt"] = pd.to_datetime(work[date_col], errors="coerce")
    work = work.dropna(subset=["_dt"])
    if work.empty:
        return {
            "warnings": append_warning(state, "No valid dated customer records for retention analysis."),
            "log": append_log(state, "retention: skipped (0 dated records)"),
        }

    orders_per_cust = work.groupby("_cust")["_dt"].count()
    total_customers = int(len(orders_per_cust))
    repeat_customers = int((orders_per_cust >= 2).sum())
    repeat_rate_pct = (repeat_customers / max(total_customers, 1)) * 100.0

    max_dt = work["_dt"].max()
    last_purchase = work.groupby("_cust")["_dt"].max()
    inactive_90d = int(((max_dt - last_purchase).dt.days > 90).sum())

    # Monthly cohort retention (most recent 6 cohorts, horizons 0..5)
    work["order_month"] = work["_dt"].dt.to_period("M")
    first_month = work.groupby("_cust")["order_month"].transform("min")
    work["cohort_month"] = first_month
    work["period_idx"] = (work["order_month"] - work["cohort_month"]).apply(lambda p: int(p.n))

    cohort_counts = (
        work[work["period_idx"] <= 5]
        .groupby(["cohort_month", "period_idx"])["_cust"]
        .nunique()
        .unstack(fill_value=0)
        .sort_index()
    )
    cohort_rows: List[Dict[str, Any]] = []
    for cohort_period, row in cohort_counts.tail(6).iterrows():
        base_size = int(row.get(0, 0))
        if base_size <= 0:
            continue
        periods = {}
        for p in range(0, 6):
            if p in row.index:
                periods[f"m{p}"] = round(float(row[p]) / base_size * 100.0, 1)
        cohort_rows.append({
            "cohort": str(cohort_period),
            "size": base_size,
            "retention_pct": periods,
        })

    results = dict(state.get("results", {}))
    results["retention"] = {
        "total_customers": total_customers,
        "repeat_customers": repeat_customers,
        "repeat_rate_pct": round(safe_float(repeat_rate_pct), 1),
        "avg_orders_per_customer": round(safe_float(orders_per_cust.mean()), 2),
        "inactive_over_90d_count": inactive_90d,
        "cohorts": cohort_rows,
    }
    results["kpis"] = {
        **results.get("kpis", {}),
        "repeat_customer_rate_pct": round(safe_float(repeat_rate_pct), 1),
    }

    return {
        "results": results,
        "log": append_log(
            state,
            f"retention: repeat rate {repeat_rate_pct:.1f}% ({repeat_customers}/{total_customers}), inactive >90d = {inactive_90d}",
        ),
    }
