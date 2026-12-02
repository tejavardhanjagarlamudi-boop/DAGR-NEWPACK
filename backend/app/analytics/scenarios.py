"""Explicit formula-based scenario simulation (never computed by an LLM)."""

from typing import Any, Dict


def simulate_scenario(
    results: Dict[str, Any],
    *,
    revenue_change_pct: float = 0.0,
    expense_change_pct: float = 0.0,
) -> Dict[str, Any]:
    """
    Compute exact arithmetic impact of percentage shocks on revenue, cost, profit, and forecast.

    If cost is absent in the dataset, cost defaults to 0 and profit equals revenue.
    """
    kpis = results.get("kpis", {})
    forecast = results.get("forecast", {})

    base_revenue = float(kpis.get("total_revenue", 0.0))
    base_cost = float(kpis.get("total_cost", 0.0))
    has_cost = "total_cost" in kpis and kpis.get("total_cost") is not None
    base_profit = float(kpis.get("total_profit", base_revenue - base_cost))
    base_margin = (base_profit / base_revenue * 100.0) if abs(base_revenue) > 1e-9 else 0.0

    rev_factor = 1.0 + (revenue_change_pct / 100.0)
    cost_factor = 1.0 + (expense_change_pct / 100.0)

    proj_revenue = base_revenue * rev_factor
    proj_cost = base_cost * cost_factor if has_cost else 0.0
    proj_profit = proj_revenue - proj_cost
    proj_margin = (proj_profit / proj_revenue * 100.0) if abs(proj_revenue) > 1e-9 else 0.0

    base_fc_total = float(forecast.get("forecast_total", 0.0))
    proj_fc_total = base_fc_total * rev_factor
    adjusted_forecast = [
        {
            "month": pt["month"],
            "baseline_forecast": float(pt["forecast"]),
            "scenario_forecast": round(float(pt["forecast"]) * rev_factor, 2),
        }
        for pt in forecast.get("forecast_points", [])
    ]

    return {
        "inputs": {
            "revenue_change_pct": round(revenue_change_pct, 2),
            "expense_change_pct": round(expense_change_pct, 2),
        },
        "baseline": {
            "revenue": round(base_revenue, 2),
            "cost": round(base_cost, 2),
            "profit": round(base_profit, 2),
            "margin_pct": round(base_margin, 2),
            "forecast_total": round(base_fc_total, 2),
        },
        "projected": {
            "revenue": round(proj_revenue, 2),
            "cost": round(proj_cost, 2),
            "profit": round(proj_profit, 2),
            "margin_pct": round(proj_margin, 2),
            "forecast_total": round(proj_fc_total, 2),
        },
        "deltas": {
            "revenue_delta": round(proj_revenue - base_revenue, 2),
            "cost_delta": round(proj_cost - base_cost, 2),
            "profit_delta": round(proj_profit - base_profit, 2),
            "margin_delta_pts": round(proj_margin - base_margin, 2),
            "forecast_delta": round(proj_fc_total - base_fc_total, 2),
        },
        "forecast_series": adjusted_forecast,
        "formula_note": (
            "Projected Revenue = Baseline Revenue * (1 + revenue_change_pct / 100); "
            "Projected Cost = Baseline Cost * (1 + expense_change_pct / 100); "
            "Projected Profit = Projected Revenue - Projected Cost."
        ),
    }
