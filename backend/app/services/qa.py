"""Natural-language Q&A grounded exclusively in stored RunResult JSON."""

import json
from typing import Any, Dict, Optional, Tuple

from backend.app.ai.providers import RuleBasedProvider, get_llm_provider
from backend.app.analytics.reporting import DISCLAIMER, verify_llm_narrative_numbers
from backend.app.core.config import get_settings


def _rule_based_qa(question: str, results: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    """Answer user questions directly from stored results JSON without inventing figures."""
    q = question.lower()
    kpis = results.get("kpis", {})
    trends = results.get("trends", {})
    forecast = results.get("forecast", {})
    prod_bd = results.get("product_breakdown", [])
    reg_bd = results.get("region_breakdown", [])
    risk = results.get("risk", {})
    retention = results.get("retention", {})
    segments = results.get("customer_segments", {}).get("segments", [])
    recs = results.get("recommendations", [])

    cited: Dict[str, Any] = {}
    parts: list[str] = []

    if any(w in q for w in ("forecast", "predict", "next", "horizon", "future", "interval", "model", "mae", "rmse", "mape")):
        if forecast:
            best = forecast.get("best_model")
            total = forecast.get("forecast_total")
            horizon = forecast.get("horizon")
            metrics = forecast.get("model_comparison", {}).get(best, {})
            cited.update({
                "best_model": best,
                "horizon_months": horizon,
                "forecast_total": total,
                "best_metrics": metrics,
            })
            parts.append(
                f"Selected model: {best} (validation: {forecast.get('validation_method')}, "
                f"MAE {metrics.get('MAE', 0):,.0f}, RMSE {metrics.get('RMSE', 0):,.0f}, MAPE {metrics.get('MAPE', 0):.2f}%). "
                f"Projected {horizon}-month total is {total:,.0f}."
            )
            pts = forecast.get("forecast_points", [])
            if pts:
                cited["first_forecast_month"] = pts[0]
                cited["last_forecast_month"] = pts[-1]
                parts.append(
                    f"Monthly projections range from {pts[0]['month']}: {pts[0]['forecast']:,.0f} "
                    f"[{pts[0]['lower_95']:,.0f}, {pts[0]['upper_95']:,.0f}] to "
                    f"{pts[-1]['month']}: {pts[-1]['forecast']:,.0f} "
                    f"[{pts[-1]['lower_95']:,.0f}, {pts[-1]['upper_95']:,.0f}]."
                )
        else:
            parts.append("No forecast was computed in this workflow run.")

    if any(w in q for w in ("profit", "margin", "cost", "revenue", "sales", "total", "average", "peak")):
        if kpis:
            cited["kpis"] = {
                k: kpis.get(k)
                for k in ("total_revenue", "total_cost", "total_profit", "profit_margin_pct", "avg_monthly_revenue", "peak_month", "peak_month_revenue")
                if k in kpis
            }
            seg_str = f"Total revenue is {kpis.get('total_revenue', 0):,.0f}"
            if "total_profit" in kpis:
                seg_str += f", total cost is {kpis.get('total_cost', 0):,.0f}, profit is {kpis.get('total_profit', 0):,.0f} (margin {kpis.get('profit_margin_pct', 0):.1f}%)"
            if kpis.get("peak_month"):
                seg_str += f". Peak month was {kpis['peak_month']} at {kpis.get('peak_month_revenue', 0):,.0f}."
            parts.append(seg_str)

    if any(w in q for w in ("product", "category", "item", "top", "best selling", "contributor")):
        if prod_bd:
            top = prod_bd[0]
            cited["top_product"] = top
            parts.append(
                f"Top {results.get('product_column', 'category')}: {top['name']} with revenue {top['revenue']:,.0f} "
                f"({top['revenue_share_pct']:.1f}% share) and profit {top['profit']:,.0f}."
            )

    if any(w in q for w in ("region", "market", "department", "location", "territory")):
        if reg_bd:
            top_r = reg_bd[0]
            cited["top_region"] = top_r
            parts.append(
                f"Top {results.get('region_column', 'group')}: {top_r['name']} with revenue {top_r['revenue']:,.0f} "
                f"({top_r['revenue_share_pct']:.1f}% revenue share)."
            )

    if any(w in q for w in ("growth", "trend", "slope", "yoy", "mom", "seasonality")):
        if trends or "mom_growth_pct" in kpis:
            cited["trends"] = trends
            cited["mom_growth_pct"] = kpis.get("mom_growth_pct")
            parts.append(
                f"Linear trend slope is {trends.get('linear_slope_per_month', 0):+,.0f}/month "
                f"(latest MoM {kpis.get('mom_growth_pct', 0):+.1f}%, period growth {trends.get('yoy_growth_pct')}%)."
            )

    if any(w in q for w in ("risk", "anomal", "outlier", "spike", "drop", "alert")):
        if risk:
            cited["risk"] = risk
            cnt = risk.get("anomaly_count", 0)
            if cnt > 0:
                months = ", ".join(a["month"] for a in risk.get("anomalies", []))
                parts.append(f"{cnt} anomalous month(s) flagged: {months}.")
            else:
                parts.append("0 anomalous months were flagged at |z| > 2.0.")

    if any(w in q for w in ("customer", "segment", "rfm", "retention", "repeat", "cohort", "churn")):
        if segments:
            cited["top_segment"] = segments[0]
            parts.append(
                f"Customer segmentation identified {len(segments)} RFM clusters; top segment '{segments[0]['segment']}' "
                f"covers {segments[0]['customer_count']} customers ({segments[0]['revenue_share_pct']:.1f}% revenue share)."
            )
        if retention:
            cited["retention"] = {
                k: retention.get(k)
                for k in ("total_customers", "repeat_customers", "repeat_rate_pct", "inactive_over_90d_count")
            }
            parts.append(
                f"Repeat customer rate is {retention.get('repeat_rate_pct', 0):.1f}% "
                f"({retention.get('repeat_customers', 0)}/{retention.get('total_customers', 0)} customers); "
                f"{retention.get('inactive_over_90d_count', 0)} inactive >90 days."
            )

    if any(w in q for w in ("recommend", "action", "advice", "should we", "next step")):
        if recs:
            cited["recommendations"] = recs
            parts.append("Key recommendations: " + " | ".join(f"{r['title']}: {r['detail']}" for r in recs[:3]))

    if not parts:
        # Generic summary from stored KPIs
        cited["kpis"] = kpis
        parts.append(
            f"Summary from stored run results: {kpis.get('total_records', 0)} clean records across "
            f"{kpis.get('months_covered', 0)} months, total measure {kpis.get('total_revenue', 0):,.0f}, "
            f"best forecast model {forecast.get('best_model', 'N/A')}."
        )

    parts.append(DISCLAIMER)
    return " ".join(parts), cited


def answer_question_from_results(
    question: str,
    results: Dict[str, Any],
    provider_override: Optional[str] = None,
) -> Tuple[str, Dict[str, Any]]:
    """
    Answer a natural-language question strictly from stored run results.

    When an external LLM provider is active, it receives ONLY the compact computed summary JSON
    and every cited number is verified against `results`; otherwise falls back to deterministic QA.
    """
    deterministic_answer, cited = _rule_based_qa(question, results)
    provider = get_llm_provider(provider_override)
    if isinstance(provider, RuleBasedProvider) or not provider.is_configured():
        return deterministic_answer, cited

    compact_summary = {
        "kpis": results.get("kpis", {}),
        "trends": results.get("trends", {}),
        "forecast": {
            k: results.get("forecast", {}).get(k)
            for k in ("validation_method", "horizon", "best_model", "residual_rmse", "empirical_coverage_pct", "model_comparison", "forecast_points", "forecast_total")
            if results.get("forecast")
        },
        "top_products": results.get("product_breakdown", [])[:5],
        "regions": results.get("region_breakdown", [])[:5],
        "risk": results.get("risk", {}),
        "retention": {k: results.get("retention", {}).get(k) for k in ("total_customers", "repeat_customers", "repeat_rate_pct", "inactive_over_90d_count")} if results.get("retention") else {},
        "segments": results.get("customer_segments", {}).get("segments", []),
        "recommendations": results.get("recommendations", []),
    }

    system_prompt = (
        "You answer business analytics questions strictly using ONLY the provided computed JSON summary. "
        "Never invent numbers. Quote exact numbers from the JSON and end with: 'Decision support only, not guaranteed outcomes.'"
    )
    user_prompt = f"Question: {question}\n\nComputed results JSON:\n{json.dumps(compact_summary)}"
    try:
        llm_reply = provider.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            timeout=get_settings().LLM_TIMEOUT_SECONDS,
        ).strip()
        if llm_reply and verify_llm_narrative_numbers(llm_reply, compact_summary):
            return llm_reply, cited
    except Exception:
        pass
    return deterministic_answer, cited
