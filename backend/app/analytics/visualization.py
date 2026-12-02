"""Chart generation node producing static PNGs for reports and chart specs for the UI."""

from pathlib import Path
from typing import Any, Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from backend.app.analytics.helpers import append_log


def node_charts(state: Dict[str, Any]) -> Dict[str, Any]:
    """Generate forecast and category breakdown PNG charts and record chart metadata."""
    results = dict(state.get("results", {}))
    run_id = str(state.get("run_id", "run"))
    charts_dir = Path(state.get("charts_dir", "./storage/charts")) / run_id
    charts_dir.mkdir(parents=True, exist_ok=True)

    charts_created: List[Dict[str, Any]] = []
    monthly_records = results.get("monthly_series", [])
    forecast_data = results.get("forecast", {})
    forecast_points = forecast_data.get("forecast_points", [])

    # 1. Actual vs Forecast line chart (solid actual vs dashed forecast + shaded 95% band)
    if monthly_records:
        actual_dates = pd.to_datetime([r["date"] for r in monthly_records])
        actual_vals = [float(r["value"]) for r in monthly_records]
        max_val = max([abs(v) for v in actual_vals] or [1.0])
        scale = 1e6 if max_val >= 1e6 else (1e3 if max_val >= 1e4 else 1.0)
        unit_label = " (millions)" if scale == 1e6 else (" (thousands)" if scale == 1e3 else "")

        fig, ax = plt.subplots(figsize=(9.5, 4.2))
        ax.plot(actual_dates, [v / scale for v in actual_vals], color="#0f172a", linewidth=2.0, label="Actual")

        if forecast_points:
            fc_dates = pd.to_datetime([p["date"] for p in forecast_points])
            fc_vals = [float(p["forecast"]) / scale for p in forecast_points]
            fc_lo = [float(p["lower_95"]) / scale for p in forecast_points]
            fc_hi = [float(p["upper_95"]) / scale for p in forecast_points]

            # Visually bridge last actual point to first forecast point with dashed style
            bridge_dates = [actual_dates[-1]] + list(fc_dates)
            bridge_vals = [actual_vals[-1] / scale] + fc_vals
            ax.plot(
                pd.DatetimeIndex(bridge_dates),
                bridge_vals,
                "--",
                color="#2563eb",
                linewidth=2.0,
                label=f"Forecast ({forecast_data.get('best_model', 'Best')})",
            )
            ax.fill_between(fc_dates, fc_lo, fc_hi, color="#2563eb", alpha=0.18, label="95% prediction interval")

        ax.set_title("Actual Performance vs. Out-of-Sample Forecast")
        ax.set_ylabel(f"{results.get('measure_name', 'Value')}{unit_label}")
        ax.grid(alpha=0.25, linestyle="--")
        ax.legend(loc="upper left")
        fig.tight_layout()
        fc_path = charts_dir / "forecast.png"
        fig.savefig(fc_path, dpi=160)
        plt.close(fig)
        charts_created.append({"id": "forecast", "title": "Actual vs Forecast", "path": str(fc_path)})

    # 2. Dashboard breakdown chart (product / region / profit share)
    prod_bd = results.get("product_breakdown", [])
    reg_bd = results.get("region_breakdown", [])
    if prod_bd or reg_bd:
        panels = int(bool(prod_bd)) + int(bool(reg_bd)) + (1 if prod_bd and any(p.get("profit", 0) > 0 for p in prod_bd) else 0)
        panels = max(1, panels)
        fig, axes = plt.subplots(1, panels, figsize=(4.2 * panels, 3.8))
        if panels == 1:
            axes_list = [axes]
        else:
            axes_list = list(axes)

        idx = 0
        if prod_bd:
            top_p = prod_bd[:8]
            names = [p["name"] for p in top_p]
            vals = [p["revenue"] for p in top_p]
            max_p = max(vals or [1.0])
            scale_p = 1e6 if max_p >= 1e6 else (1e3 if max_p >= 1e4 else 1.0)
            axes_list[idx].bar(names, [v / scale_p for v in vals], color="#0f766e")
            axes_list[idx].set_title(f"Revenue by {results.get('product_column', 'Category')}")
            axes_list[idx].tick_params(axis="x", rotation=28)
            idx += 1

        if reg_bd and idx < len(axes_list):
            top_r = reg_bd[:8]
            names_r = [r["name"] for r in top_r]
            vals_r = [r["revenue"] for r in top_r]
            max_r = max(vals_r or [1.0])
            scale_r = 1e6 if max_r >= 1e6 else (1e3 if max_r >= 1e4 else 1.0)
            axes_list[idx].bar(names_r, [v / scale_r for v in vals_r], color="#d97706")
            axes_list[idx].set_title(f"Revenue by {results.get('region_column', 'Group')}")
            axes_list[idx].tick_params(axis="x", rotation=28)
            idx += 1

        if prod_bd and idx < len(axes_list) and any(p.get("profit", 0) > 0 for p in prod_bd):
            pos_p = [p for p in prod_bd[:6] if p.get("profit", 0) > 0]
            axes_list[idx].pie(
                [p["profit"] for p in pos_p],
                labels=[p["name"] for p in pos_p],
                autopct="%1.0f%%",
            )
            axes_list[idx].set_title("Profit Share")

        fig.tight_layout()
        dash_path = charts_dir / "dashboard.png"
        fig.savefig(dash_path, dpi=160)
        plt.close(fig)
        charts_created.append({"id": "dashboard", "title": "Category & Regional Breakdown", "path": str(dash_path)})

    # 3. Model comparison MAE bar chart
    model_comp = forecast_data.get("model_comparison", {})
    if model_comp:
        names_m = list(model_comp.keys())
        maes = [float(model_comp[n]["MAE"]) for n in names_m]
        best = forecast_data.get("best_model")
        bar_colors = ["#2563eb" if n == best else "#94a3b8" for n in names_m]
        fig, ax = plt.subplots(figsize=(7.5, 3.6))
        ax.bar(names_m, maes, color=bar_colors)
        ax.set_title("Rolling-Origin Hold-Out MAE by Model (Lower is Better)")
        ax.set_ylabel("MAE")
        ax.tick_params(axis="x", rotation=18)
        ax.grid(axis="y", alpha=0.25, linestyle="--")
        fig.tight_layout()
        comp_path = charts_dir / "model_comparison.png"
        fig.savefig(comp_path, dpi=160)
        plt.close(fig)
        charts_created.append({"id": "model_comparison", "title": "Model Comparison", "path": str(comp_path)})

    results["charts_config"] = charts_created
    return {
        "results": results,
        "log": append_log(
            state,
            f"charts: generated {len(charts_created)} chart artifact(s) ({', '.join(c['id'] for c in charts_created) or 'none'})",
        ),
    }
