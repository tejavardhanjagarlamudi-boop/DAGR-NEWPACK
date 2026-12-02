"""Executive narrative builder for reports with strict numeric verification and deterministic fallback."""

import json
from typing import Any, Dict, Optional

from backend.app.ai.providers import RuleBasedProvider, get_llm_provider
from backend.app.analytics.reporting import DISCLAIMER, verify_llm_narrative_numbers
from backend.app.core.config import get_settings


def build_deterministic_narrative(dataset_name: str, results: Dict[str, Any]) -> str:
    """Build a crisp executive summary paragraph strictly from computed metrics."""
    kpis = results.get("kpis", {})
    trends = results.get("trends", {})
    forecast = results.get("forecast", {})
    risk = results.get("risk", {})

    parts = [
        f"Analysis of {dataset_name} covered {kpis.get('total_records', 0)} clean records across "
        f"{kpis.get('months_covered', 0)} months, recording total measured value of {kpis.get('total_revenue', 0):,.2f}."
    ]
    if "total_profit" in kpis:
        parts.append(
            f"Observed total cost was {kpis.get('total_cost', 0):,.2f}, yielding net profit of "
            f"{kpis.get('total_profit', 0):,.2f} ({kpis.get('profit_margin_pct', 0):.1f}% margin)."
        )
    if trends.get("yoy_growth_pct") is not None:
        parts.append(
            f"Trend estimation indicates {trends['yoy_growth_pct']:+.1f}% period growth with a linear slope of "
            f"{trends.get('linear_slope_per_month', 0):+,.2f}/month."
        )
    if forecast:
        best = forecast.get("best_model", "N/A")
        metrics = forecast.get("model_comparison", {}).get(best, {})
        parts.append(
            f"Using {forecast.get('validation_method', 'rolling_origin')} validation, {best} achieved the lowest "
            f"error (MAE {metrics.get('MAE', 0):,.2f}) and projects {forecast.get('forecast_total', 0):,.2f} over the next "
            f"{forecast.get('horizon', 0)} months."
        )
    if risk:
        parts.append(
            f"Anomaly screening flagged {risk.get('anomaly_count', 0)} outlier month(s) at |z| > 2.0."
        )
    parts.append(DISCLAIMER)
    return " ".join(parts)


def generate_executive_narrative(
    dataset_name: str,
    results: Dict[str, Any],
    provider_override: Optional[str] = None,
) -> str:
    """Generate a report narrative via LLM when active, verifying every number before accepting."""
    deterministic = build_deterministic_narrative(dataset_name, results)
    provider = get_llm_provider(provider_override)
    if isinstance(provider, RuleBasedProvider) or not provider.is_configured():
        return deterministic

    compact_summary = {
        "dataset_name": dataset_name,
        "kpis": results.get("kpis", {}),
        "trends": results.get("trends", {}),
        "forecast": {
            k: results.get("forecast", {}).get(k)
            for k in ("validation_method", "horizon", "best_model", "model_comparison", "forecast_total")
            if results.get("forecast")
        },
        "risk": {"anomaly_count": results.get("risk", {}).get("anomaly_count", 0)} if results.get("risk") else {},
    }

    system_prompt = (
        "Write a concise 3-4 sentence executive analytics summary using ONLY the exact numbers in the JSON summary. "
        "Do not invent metrics or round differently than needed. End with a clear statistical disclaimer."
    )
    user_prompt = f"Summary JSON:\n{json.dumps(compact_summary)}"
    try:
        candidate = provider.generate_text(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            timeout=get_settings().LLM_TIMEOUT_SECONDS,
        ).strip()
        if candidate and verify_llm_narrative_numbers(candidate, compact_summary):
            return candidate
    except Exception:
        pass
    return deterministic
