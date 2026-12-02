"""Risk and anomaly detection node (rolling z-score, IsolationForest, and trend alerts)."""

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from backend.app.analytics.helpers import append_log, append_warning, safe_float


def node_risk(state: Dict[str, Any]) -> Dict[str, Any]:
    """Detect anomalous months via rolling z-score + IsolationForest and flag declining trends."""
    results = dict(state.get("results", {}))
    monthly_records = results.get("monthly_series", [])
    if not monthly_records:
        return {
            "warnings": append_warning(state, "No monthly series present; skipped risk anomaly scan."),
            "log": append_log(state, "risk: skipped (no monthly series)"),
        }

    df_m = pd.DataFrame(monthly_records)
    values = df_m["value"].astype(float)
    orders = df_m["orders"].astype(float) if "orders" in df_m.columns else pd.Series(np.ones(len(df_m)))

    rolling_mean = values.rolling(12, min_periods=min(6, len(values))).mean()
    rolling_std = values.rolling(12, min_periods=min(6, len(values))).std().replace(0.0, np.nan)
    z_scores = ((values - rolling_mean) / rolling_std).fillna(0.0)

    iso_flags = np.ones(len(df_m), dtype=int)
    if len(df_m) >= 8:
        feats = np.column_stack([values.to_numpy(dtype=float), orders.to_numpy(dtype=float)])
        iso = IsolationForest(contamination=min(0.12, max(0.05, 2.0 / len(df_m))), random_state=0)
        iso_flags = iso.fit_predict(feats)

    anomalies: List[Dict[str, Any]] = []
    for idx in range(len(df_m)):
        row = df_m.iloc[idx]
        z = float(z_scores.iloc[idx])
        is_iso = int(iso_flags[idx]) == -1
        if abs(z) > 2.0 or (is_iso and abs(z) > 1.5):
            severity = "high" if abs(z) >= 3.0 or (abs(z) > 2.0 and is_iso) else "medium"
            expected = safe_float(rolling_mean.iloc[idx], float(values.mean()))
            direction = "spike above" if float(row["value"]) >= expected else "drop below"
            anomalies.append({
                "month": str(row["month"]),
                "value": round(safe_float(row["value"]), 2),
                "rolling_mean": round(expected, 2),
                "z_score": round(safe_float(z), 2),
                "isolation_forest_flag": is_iso,
                "severity": severity,
                "explanation": (
                    f"{row['month']} showed a {direction} rolling average "
                    f"(observed {float(row['value']):,.0f} vs rolling mean {expected:,.0f}, z={z:+.2f})."
                ),
            })

    trends = results.get("trends", {})
    risk_alerts: List[Dict[str, Any]] = []
    if trends.get("declining_alert"):
        risk_alerts.append({
            "type": "declining_trend",
            "severity": "high",
            "message": (
                f"Declining trajectory detected: slope {trends.get('linear_slope_per_month', 0):,.0f}/month "
                f"and recent 3-month momentum {trends.get('recent_3m_momentum_pct', 0):+.1f}%."
            ),
        })

    results["risk"] = {
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
        "declining_trend_alert": bool(trends.get("declining_alert", False)),
        "alerts": risk_alerts,
        "z_threshold": 2.0,
    }
    results["kpis"] = {
        **results.get("kpis", {}),
        "anomaly_months_count": len(anomalies),
    }

    return {
        "results": results,
        "log": append_log(state, f"risk: {len(anomalies)} anomalous month(s) flagged (|z|>2)"),
    }
