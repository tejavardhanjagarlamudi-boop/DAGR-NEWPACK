"""Server-side self-contained HTML report generator."""

import base64
from html import escape
from pathlib import Path
from typing import Any, Dict

from backend.app.analytics.reporting import DISCLAIMER


def build_html_report(
    *,
    dataset_name: str,
    run_id: str,
    planner_used: str,
    spec: Dict[str, Any],
    results: Dict[str, Any],
    narrative: str | None = None,
) -> str:
    """Render a self-contained HTML report with embedded base64 chart images."""
    kpis_html = "".join(
        f"<tr><td>{escape(k.replace('_', ' ').title())}</td><td><strong>{escape(f'{v:,.2f}' if isinstance(v, float) else str(v))}</strong></td></tr>"
        for k, v in results.get("kpis", {}).items()
    )

    forecast = results.get("forecast", {})
    fc_rows = "".join(
        f"<tr><td>{escape(str(p['month']))}</td><td>{p['forecast']:,.2f}</td><td>{p['lower_95']:,.2f}</td><td>{p['upper_95']:,.2f}</td></tr>"
        for p in forecast.get("forecast_points", [])
    )
    model_rows = "".join(
        f"<tr><td>{escape(name)}</td><td>{m.get('MAE', 0):,.2f}</td><td>{m.get('RMSE', 0):,.2f}</td><td>{m.get('MAPE', 0):.2f}%</td></tr>"
        for name, m in forecast.get("model_comparison", {}).items()
    )

    charts_html = ""
    for ch in results.get("charts_config", []):
        p = Path(ch.get("path", ""))
        if p.exists():
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            charts_html += f"<div class='card'><h3>{escape(ch.get('title', 'Chart'))}</h3><img src='data:image/png;base64,{b64}' style='max-width:100%;border-radius:8px;'/></div>"

    recs_html = "".join(
        f"<li><strong>{escape(r['title'])}</strong> ({escape(r['metric_cited'])}): {escape(r['detail'])}</li>"
        for r in results.get("recommendations", [])
    )

    narrative_html = f"<div class='card'><h2>Executive Narrative</h2><p>{escape(narrative)}</p></div>" if narrative else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>D.A.G.R Analytics Report - {escape(dataset_name)}</title>
<style>
  body {{ font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif; margin: 32px auto; max-width: 960px; color: #0f172a; background: #f8fafc; line-height: 1.5; }}
  .card {{ background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
  h1 {{ margin: 0 0 6px; font-size: 24px; }}
  h2 {{ margin-top: 0; font-size: 16px; color: #1d4ed8; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; }}
  th {{ background: #f1f5f9; }}
  .meta {{ color: #475569; font-size: 13px; }}
  .disclaimer {{ font-size: 12px; color: #475569; border-left: 3px solid #2563eb; padding-left: 12px; }}
</style>
</head>
<body>
  <div class="card">
    <h1>D.A.G.R — Business Analytics Report</h1>
    <p class="meta">Dataset: <strong>{escape(dataset_name)}</strong> | Run ID: <code>{escape(run_id)}</code> | Planner: <code>{escape(planner_used)}</code> | Nodes: {escape(', '.join(spec.get('nodes', [])))}</p>
  </div>
  {narrative_html}
  <div class="card">
    <h2>Observed Key Statistics</h2>
    <table><thead><tr><th>Metric</th><th>Value</th></tr></thead><tbody>{kpis_html}</tbody></table>
  </div>
  {charts_html}
  <div class="card">
    <h2>Model Comparison ({escape(str(forecast.get('validation_method', 'N/A')))})</h2>
    <p class="meta">Selected best model: <strong>{escape(str(forecast.get('best_model', 'N/A')))}</strong> | Empirical coverage: {escape(str(forecast.get('empirical_coverage_pct', 'N/A')))}%</p>
    <table><thead><tr><th>Model</th><th>MAE</th><th>RMSE</th><th>MAPE</th></tr></thead><tbody>{model_rows}</tbody></table>
  </div>
  <div class="card">
    <h2>Forecast ({escape(str(forecast.get('horizon', 6)))} Months)</h2>
    <table><thead><tr><th>Month</th><th>Forecast</th><th>Lower 95%</th><th>Upper 95%</th></tr></thead><tbody>{fc_rows}</tbody></table>
  </div>
  <div class="card">
    <h2>Prescriptive Recommendations</h2>
    <ul>{recs_html}</ul>
    <p class="disclaimer">{escape(results.get('disclaimer', DISCLAIMER))}</p>
  </div>
</body>
</html>"""
