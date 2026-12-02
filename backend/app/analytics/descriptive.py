"""Descriptive and diagnostic analytics workflow nodes (column-role aware)."""

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from backend.app.analytics.helpers import (
    append_log,
    append_warning,
    coerce_numeric,
    get_run_dataframe,
    resolve_col,
    safe_float,
)


def node_monthly_revenue(state: Dict[str, Any]) -> Dict[str, Any]:
    """Aggregate primary numeric measure into a monthly time series with MoM growth."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    date_col = resolve_col(df, "date", mapping)
    rev_col = resolve_col(df, "revenue", mapping)

    if not date_col or not rev_col:
        raise ValueError("monthly_revenue requires both a date column and a primary numeric measure.")

    work = df[[date_col, rev_col]].dropna(subset=[date_col]).copy()
    work[date_col] = pd.to_datetime(work[date_col])
    work[rev_col] = coerce_numeric(work[rev_col]).fillna(0.0)

    monthly_series = work.set_index(date_col)[rev_col].resample("MS").sum().sort_index()
    counts_series = work.set_index(date_col)[rev_col].resample("MS").count().sort_index()

    monthly_records: List[Dict[str, Any]] = []
    cumulative = 0.0
    for dt_raw, val in monthly_series.items():
        dt = pd.Timestamp(str(dt_raw))
        v = safe_float(val)
        cumulative += v
        monthly_records.append({
            "month": dt.strftime("%Y-%m"),
            "date": dt.strftime("%Y-%m-%d"),
            "value": round(v, 2),
            "cumulative": round(cumulative, 2),
            "orders": int(counts_series.get(dt_raw, 0)),
        })

    mom_growth = 0.0
    if len(monthly_series) >= 2 and abs(float(monthly_series.iloc[-2])) > 1e-9:
        mom_growth = (float(monthly_series.iloc[-1]) - float(monthly_series.iloc[-2])) / float(monthly_series.iloc[-2]) * 100.0

    peak_dt = pd.Timestamp(str(monthly_series.idxmax())) if not monthly_series.empty else None
    low_dt = pd.Timestamp(str(monthly_series.idxmin())) if not monthly_series.empty else None

    results = dict(state.get("results", {}))
    results["monthly_series"] = monthly_records
    results["measure_name"] = rev_col
    results["date_column"] = date_col
    latest_ts = pd.Timestamp(str(monthly_series.index[-1])) if not monthly_series.empty else None
    results["kpis"] = {
        **results.get("kpis", {}),
        "months_covered": int(len(monthly_series)),
        "total_revenue": round(safe_float(monthly_series.sum()), 2),
        "avg_monthly_revenue": round(safe_float(monthly_series.mean()), 2),
        "latest_month": latest_ts.strftime("%Y-%m") if latest_ts is not None else None,
        "latest_month_revenue": round(safe_float(monthly_series.iloc[-1]), 2) if not monthly_series.empty else 0.0,
        "mom_growth_pct": round(safe_float(mom_growth), 2),
        "peak_month": peak_dt.strftime("%Y-%m") if peak_dt is not None else None,
        "peak_month_revenue": round(safe_float(monthly_series.max()), 2) if not monthly_series.empty else 0.0,
        "lowest_month": low_dt.strftime("%Y-%m") if low_dt is not None else None,
        "lowest_month_revenue": round(safe_float(monthly_series.min()), 2) if not monthly_series.empty else 0.0,
        "total_records": int(len(df)),
    }

    return {
        "results": results,
        "log": append_log(
            state,
            f"monthly_revenue: {len(monthly_series)} months, latest {results['kpis']['latest_month_revenue']:,.0f}, MoM {mom_growth:+.1f}%",
        ),
    }


def node_profit(state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute total revenue, cost, profit, margin, and monthly profit breakdown."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    rev_col = resolve_col(df, "revenue", mapping)
    cost_col = resolve_col(df, "cost", mapping)
    profit_col = resolve_col(df, "profit", mapping)
    date_col = resolve_col(df, "date", mapping)

    if not rev_col:
        raise ValueError("profit node requires a revenue/measure column.")

    rev_series = coerce_numeric(df[rev_col]).fillna(0.0)
    total_rev = safe_float(rev_series.sum())

    if cost_col and cost_col in df.columns:
        cost_series = coerce_numeric(df[cost_col]).fillna(0.0)
        profit_series = rev_series - cost_series
        total_cost = safe_float(cost_series.sum())
        total_profit = safe_float(profit_series.sum())
    elif profit_col and profit_col in df.columns:
        profit_series = coerce_numeric(df[profit_col]).fillna(0.0)
        total_profit = safe_float(profit_series.sum())
        total_cost = max(0.0, total_rev - total_profit)
    else:
        return {
            "warnings": append_warning(state, "Cost/profit column not available; skipped profit breakdown."),
            "log": append_log(state, "profit: skipped (no cost or profit column mapped)"),
        }

    margin_pct = (total_profit / total_rev * 100.0) if abs(total_rev) > 1e-9 else 0.0

    results = dict(state.get("results", {}))
    results["kpis"] = {
        **results.get("kpis", {}),
        "total_revenue": round(total_rev, 2),
        "total_cost": round(total_cost, 2),
        "total_profit": round(total_profit, 2),
        "profit_margin_pct": round(margin_pct, 2),
    }

    # Monthly profit attachment
    if date_col and date_col in df.columns:
        tmp = pd.DataFrame({
            "date": pd.to_datetime(df[date_col]),
            "rev": rev_series.values,
            "cost": (rev_series - profit_series).values,
            "profit": profit_series.values,
        }).dropna(subset=["date"])
        monthly_p = tmp.set_index("date")[["rev", "cost", "profit"]].resample("MS").sum().sort_index()
        results["monthly_profit"] = [
            {
                "month": pd.Timestamp(str(idx)).strftime("%Y-%m"),
                "revenue": round(safe_float(row["rev"]), 2),
                "cost": round(safe_float(row["cost"]), 2),
                "profit": round(safe_float(row["profit"]), 2),
            }
            for idx, row in monthly_p.iterrows()
        ]

    return {
        "results": results,
        "log": append_log(
            state,
            f"profit: revenue {total_rev:,.0f}, profit {total_profit:,.0f}, margin {margin_pct:.1f}%",
        ),
    }


def node_top_products(state: Dict[str, Any]) -> Dict[str, Any]:
    """Rank top/bottom categories (products/items) by revenue, profit, and order count."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    prod_col = resolve_col(df, "product", mapping)
    rev_col = resolve_col(df, "revenue", mapping)
    cost_col = resolve_col(df, "cost", mapping)
    qty_col = resolve_col(df, "quantity", mapping)

    if not prod_col or not rev_col:
        return {
            "warnings": append_warning(state, "No category/product dimension mapped; skipped category ranking."),
            "log": append_log(state, "top_products: skipped (no product/category column)"),
        }

    work = df.copy()
    work["_rev"] = coerce_numeric(work[rev_col]).fillna(0.0)
    work["_cost"] = coerce_numeric(work[cost_col]).fillna(0.0) if cost_col and cost_col in work.columns else 0.0
    work["_profit"] = work["_rev"] - work["_cost"]
    work["_qty"] = coerce_numeric(work[qty_col]).fillna(1.0) if qty_col and qty_col in work.columns else 1.0

    grouped = (
        work.groupby(work[prod_col].astype(str))
        .agg(
            revenue=("_rev", "sum"),
            cost=("_cost", "sum"),
            profit=("_profit", "sum"),
            units=("_qty", "sum"),
            orders=("_rev", "count"),
        )
        .sort_values("profit" if cost_col else "revenue", ascending=False)
    )

    total_rev = max(float(grouped["revenue"].sum()), 1e-9)
    total_profit = float(grouped["profit"].sum())

    breakdown: List[Dict[str, Any]] = []
    for name, row in grouped.iterrows():
        rev_v = safe_float(row["revenue"])
        prof_v = safe_float(row["profit"])
        breakdown.append({
            "name": str(name),
            "revenue": round(rev_v, 2),
            "cost": round(safe_float(row["cost"]), 2),
            "profit": round(prof_v, 2),
            "units": int(round(safe_float(row["units"]))),
            "orders": int(row["orders"]),
            "revenue_share_pct": round(rev_v / total_rev * 100.0, 2),
            "profit_share_pct": round(prof_v / total_profit * 100.0, 2) if abs(total_profit) > 1e-9 else 0.0,
        })

    results = dict(state.get("results", {}))
    results["product_breakdown"] = breakdown
    results["product_column"] = prod_col
    if breakdown:
        results["kpis"] = {
            **results.get("kpis", {}),
            "top_product": breakdown[0]["name"],
            "top_product_profit": breakdown[0]["profit"],
            "bottom_product": breakdown[-1]["name"],
        }

    top_label = breakdown[0]["name"] if breakdown else "N/A"
    top_val = breakdown[0]["profit" if cost_col else "revenue"] if breakdown else 0.0
    return {
        "results": results,
        "log": append_log(state, f"top_products: top {prod_col} = {top_label} ({top_val:,.0f})"),
    }


def node_regional(state: Dict[str, Any]) -> Dict[str, Any]:
    """Group revenue/profit by secondary category (region/department) plus numeric correlations & scatter."""
    df = get_run_dataframe(state)
    mapping = state.get("column_mapping") or {}
    reg_col = resolve_col(df, "region", mapping) or resolve_col(df, "department", mapping)
    rev_col = resolve_col(df, "revenue", mapping)
    cost_col = resolve_col(df, "cost", mapping)
    qty_col = resolve_col(df, "quantity", mapping)

    results = dict(state.get("results", {}))

    if reg_col and rev_col and reg_col in df.columns:
        work = df.copy()
        work["_rev"] = coerce_numeric(work[rev_col]).fillna(0.0)
        work["_cost"] = coerce_numeric(work[cost_col]).fillna(0.0) if cost_col and cost_col in work.columns else 0.0
        work["_profit"] = work["_rev"] - work["_cost"]

        grouped = (
            work.groupby(work[reg_col].astype(str))
            .agg(revenue=("_rev", "sum"), cost=("_cost", "sum"), profit=("_profit", "sum"), orders=("_rev", "count"))
            .sort_values("revenue", ascending=False)
        )
        total_rev = max(float(grouped["revenue"].sum()), 1e-9)
        region_breakdown = [
            {
                "name": str(name),
                "revenue": round(safe_float(row["revenue"]), 2),
                "cost": round(safe_float(row["cost"]), 2),
                "profit": round(safe_float(row["profit"]), 2),
                "orders": int(row["orders"]),
                "revenue_share_pct": round(safe_float(row["revenue"]) / total_rev * 100.0, 2),
            }
            for name, row in grouped.iterrows()
        ]
        results["region_breakdown"] = region_breakdown
        results["region_column"] = reg_col
        if region_breakdown:
            results["kpis"] = {
                **results.get("kpis", {}),
                "top_region": region_breakdown[0]["name"],
                "top_region_share_pct": region_breakdown[0]["revenue_share_pct"],
            }

    # Numeric correlation matrix + scatter data (max 200 sampled points for UI responsiveness)
    num_df = df.select_dtypes(include=[np.number]).copy()
    if len(num_df.columns) >= 2 and len(num_df) >= 3:
        corr = num_df.corr().fillna(0.0)
        cols = [str(c) for c in corr.columns[:8]]
        results["correlation_matrix"] = {
            "columns": cols,
            "values": [[round(safe_float(corr.loc[r, c]), 3) for c in cols] for r in cols],
        }
        x_col = qty_col if qty_col and qty_col in num_df.columns else cols[0]
        y_col = rev_col if rev_col and rev_col in num_df.columns and rev_col != x_col else cols[1]
        sample = df[[x_col, y_col]].dropna().head(200)
        results["scatter_points"] = {
            "x_label": x_col,
            "y_label": y_col,
            "points": [
                {"x": round(safe_float(row[x_col]), 2), "y": round(safe_float(row[y_col]), 2)}
                for _, row in sample.iterrows()
            ],
        }

    top_reg = results.get("region_breakdown", [{}])[0] if results.get("region_breakdown") else {}
    return {
        "results": results,
        "log": append_log(
            state,
            f"regional: top {reg_col or 'group'} = {top_reg.get('name', 'N/A')} ({top_reg.get('revenue_share_pct', 0.0):.1f}%)",
        ),
    }


def node_trends(state: Dict[str, Any]) -> Dict[str, Any]:
    """Compute linear trend slope, YoY growth, recent momentum, and seasonality strength."""
    results = dict(state.get("results", {}))
    monthly_records = results.get("monthly_series", [])
    if len(monthly_records) < 2:
        return {
            "warnings": append_warning(state, "Fewer than 2 monthly observations; skipped trend analysis."),
            "log": append_log(state, "trends: skipped (fewer than 2 months)"),
        }

    values = np.array([float(r["value"]) for r in monthly_records], dtype=float)
    x = np.arange(len(values), dtype=float)
    slope, intercept = np.polyfit(x, values, 1)
    fitted = slope * x + intercept
    ss_res = float(np.sum((values - fitted) ** 2))
    ss_tot = float(np.sum((values - np.mean(values)) ** 2))
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-9 else 0.0

    yoy_growth = None
    yoy_label = "N/A"
    if len(values) >= 24:
        prev_12 = float(values[-24:-12].sum())
        last_12 = float(values[-12:].sum())
        if abs(prev_12) > 1e-9:
            yoy_growth = (last_12 - prev_12) / prev_12 * 100.0
            yoy_label = f"{yoy_growth:+.1f}%"
    elif len(values) >= 6:
        mid = len(values) // 2
        first_half = float(values[:mid].mean())
        second_half = float(values[mid:].mean())
        if abs(first_half) > 1e-9:
            yoy_growth = (second_half - first_half) / first_half * 100.0
            yoy_label = f"{yoy_growth:+.1f}% (period half)"

    recent_momentum_pct = 0.0
    if len(values) >= 6:
        prev_3 = float(values[-6:-3].sum())
        last_3 = float(values[-3:].sum())
        if abs(prev_3) > 1e-9:
            recent_momentum_pct = (last_3 - prev_3) / prev_3 * 100.0

    # Seasonality calendar averages
    df_m = pd.DataFrame(monthly_records)
    df_m["cal_month"] = pd.to_datetime(df_m["date"]).dt.month
    cal_means = df_m.groupby("cal_month")["value"].mean()
    seasonality_cv = float(cal_means.std() / cal_means.mean()) if len(cal_means) > 1 and abs(cal_means.mean()) > 1e-9 else 0.0

    declining = bool(slope < 0 and recent_momentum_pct < -5.0)

    results["trends"] = {
        "linear_slope_per_month": round(safe_float(slope), 2),
        "r_squared": round(safe_float(r2), 4),
        "yoy_growth_pct": round(safe_float(yoy_growth), 2) if yoy_growth is not None else None,
        "yoy_available": len(values) >= 24,
        "recent_3m_momentum_pct": round(safe_float(recent_momentum_pct), 2),
        "seasonality_cv": round(safe_float(seasonality_cv), 3),
        "declining_alert": declining,
    }
    results["kpis"] = {
        **results.get("kpis", {}),
        "yoy_growth_pct": round(safe_float(yoy_growth), 2) if yoy_growth is not None else None,
        "linear_slope_per_month": round(safe_float(slope), 2),
    }

    return {
        "results": results,
        "log": append_log(
            state,
            f"trends: slope {slope:,.0f}/month, growth {yoy_label}, 3m momentum {recent_momentum_pct:+.1f}%",
        ),
    }
