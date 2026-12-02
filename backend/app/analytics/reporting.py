"""Prescriptive recommendations node with deterministic rules and verified numeric grounding."""

import json
import re
from typing import Any, Dict, List, Optional, Set

from backend.app.analytics.helpers import append_log


DISCLAIMER = "Decision support only: forecasts and recommendations are statistical estimates, not guaranteed business outcomes."


def _collect_allowed_numbers(results: Dict[str, Any]) -> Set[str]:
    """Collect formatted and raw numeric strings present in computed results for LLM grounding checks."""
    allowed: Set[str] = set()
    raw_text = json.dumps(results, default=str)
    for match in re.findall(r"-?\d+(?:\.\d+)?", raw_text):
        allowed.add(match)
        try:
            f = float(match)
            allowed.add(f"{f:.0f}")
            allowed.add(f"{f:.1f}")
            allowed.add(f"{f:.2f}")
            allowed.add(f"{abs(f):.0f}")
            allowed.add(f"{abs(f):.1f}")
            allowed.add(f"{abs(f):.2f}")
        except ValueError:
            pass
    return allowed


def verify_llm_narrative_numbers(text: str, results: Dict[str, Any]) -> bool:
    """Verify that every numeric token mentioned in LLM narrative appears in computed results."""
    allowed = _collect_allowed_numbers(results)
    cleaned = text.replace(",", "")
    for num in re.findall(r"-?\d+(?:\.\d+)?", cleaned):
        if num not in allowed:
            return False
    return True


def build_rule_based_recommendations(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Generate structured recommendations directly from computed analytics results."""
    recs: List[Dict[str, Any]] = []
    kpis = results.get("kpis", {})
    trends = results.get("trends", {})
    prod_bd = results.get("product_breakdown", [])
    reg_bd = results.get("region_breakdown", [])
    risk = results.get("risk", {})
    forecast = results.get("forecast", {})
    retention = results.get("retention", {})
    segments = results.get("customer_segments", {}).get("segments", [])

    yoy = trends.get("yoy_growth_pct")
    if yoy is not None:
        if yoy > 0:
            recs.append({
                "title": "Sustain Growth & Peak Capacity",
                "detail": f"Period growth is {yoy:+.1f}% (linear slope {trends.get('linear_slope_per_month', 0):+,.0f}/month). Align inventory and staffing ahead of seasonal peaks.",
                "metric_cited": f"Growth {yoy:+.1f}%",
                "priority": "medium",
            })
        elif yoy < 0:
            recs.append({
                "title": "Address Negative Trajectory",
                "detail": f"Period growth declined by {yoy:.1f}% (3-month momentum {trends.get('recent_3m_momentum_pct', 0):+.1f}%). Audit pricing, discounting, and underperforming segments.",
                "metric_cited": f"Growth {yoy:.1f}%",
                "priority": "high",
            })

    if prod_bd:
        top_p = prod_bd[0]
        bottom_p = prod_bd[-1]
        recs.append({
            "title": f"Prioritize High-Contribution Category ({top_p['name']})",
            "detail": (
                f"{top_p['name']} leads contribution with revenue {top_p['revenue']:,.0f} "
                f"({top_p['revenue_share_pct']:.1f}% share). Review margin and availability for {bottom_p['name']} ({bottom_p['revenue_share_pct']:.1f}% share)."
            ),
            "metric_cited": f"{top_p['name']} share {top_p['revenue_share_pct']:.1f}%",
            "priority": "medium",
        })

    if reg_bd:
        top_r = reg_bd[0]
        recs.append({
            "title": f"Replicate Top Segment Playbook ({top_r['name']})",
            "detail": f"{top_r['name']} accounts for {top_r['revenue_share_pct']:.1f}% of revenue ({top_r['revenue']:,.0f}).",
            "metric_cited": f"{top_r['name']} {top_r['revenue_share_pct']:.1f}%",
            "priority": "low",
        })

    if risk.get("anomaly_count", 0) > 0:
        first = risk["anomalies"][0]
        recs.append({
            "title": "Investigate Flagged Anomaly Months",
            "detail": f"{risk['anomaly_count']} anomalous month(s) detected (e.g., {first['month']} with z-score {first['z_score']:+.2f}). Verify one-off events or data quality.",
            "metric_cited": f"{risk['anomaly_count']} anomalies",
            "priority": "high",
        })

    if forecast:
        best_model = forecast.get("best_model", "BestModel")
        fc_total = forecast.get("forecast_total", 0.0)
        horizon = forecast.get("horizon", 6)
        recs.append({
            "title": "Plan Against Rolling-Origin Forecast Band",
            "detail": (
                f"Model {best_model} projects {fc_total:,.0f} total over the next {horizon} months "
                f"(RMSE {forecast.get('residual_rmse', 0):,.0f}). Plan budgets across the 95% confidence band rather than the point estimate alone."
            ),
            "metric_cited": f"{horizon}m forecast {fc_total:,.0f}",
            "priority": "medium",
        })

    if retention:
        rep_rate = retention.get("repeat_rate_pct", 0.0)
        inact = retention.get("inactive_over_90d_count", 0)
        recs.append({
            "title": "Re-Engage Inactive Customers",
            "detail": f"Repeat purchase rate is {rep_rate:.1f}% with {inact} customer(s) inactive >90 days. Target dormant accounts with win-back campaigns.",
            "metric_cited": f"Repeat {rep_rate:.1f}%",
            "priority": "high" if inact > 0 else "low",
        })
    elif segments:
        top_seg = segments[0]
        recs.append({
            "title": f"Retain Top RFM Segment ({top_seg['segment']})",
            "detail": f"{top_seg['customer_count']} customers in '{top_seg['segment']}' drive {top_seg['revenue_share_pct']:.1f}% of total revenue.",
            "metric_cited": f"{top_seg['revenue_share_pct']:.1f}% share",
            "priority": "medium",
        })

    if not recs:
        recs.append({
            "title": "Baseline Health Summary",
            "detail": f"Processed {kpis.get('total_records', 0)} records successfully. Review descriptive metrics and data quality score.",
            "metric_cited": f"{kpis.get('total_records', 0)} records",
            "priority": "low",
        })

    return recs


def node_report(state: Dict[str, Any]) -> Dict[str, Any]:
    """Assemble final recommendations and executive summary grounded in computed values."""
    results = dict(state.get("results", {}))
    recommendations = build_rule_based_recommendations(results)
    results["recommendations"] = recommendations
    results["disclaimer"] = DISCLAIMER

    return {
        "results": results,
        "log": append_log(state, f"report: prepared {len(recommendations)} grounded recommendation(s)"),
    }
