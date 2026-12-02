"""Server-side multi-sheet Excel report generator using openpyxl."""

from io import BytesIO
from typing import Any, Dict

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from backend.app.analytics.reporting import DISCLAIMER


def build_xlsx_report_bytes(
    *,
    dataset_name: str,
    run_id: str,
    planner_used: str,
    results: Dict[str, Any],
) -> bytes:
    """Create a structured multi-sheet Excel workbook matching dashboard data."""
    wb = Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # Sheet 1: Summary & KPIs
    ws_kpi = wb.active
    assert ws_kpi is not None
    ws_kpi.title = "Summary_KPIs"
    ws_kpi.append(["Dataset", dataset_name])
    ws_kpi.append(["Run ID", run_id])
    ws_kpi.append(["Planner Used", planner_used])
    ws_kpi.append(["Disclaimer", results.get("disclaimer", DISCLAIMER)])
    ws_kpi.append([])
    ws_kpi.append(["Metric", "Value"])
    for cell in ws_kpi[6]:
        cell.fill = header_fill
        cell.font = header_font
    for k, v in results.get("kpis", {}).items():
        ws_kpi.append([k.replace("_", " ").title(), v])

    # Sheet 2: Actual Monthly Series
    ws_monthly = wb.create_sheet("Actual_Monthly")
    ws_monthly.append(["Month", "Date", "Value", "Cumulative", "Orders"])
    for cell in ws_monthly[1]:
        cell.fill = header_fill
        cell.font = header_font
    for row in results.get("monthly_series", []):
        ws_monthly.append([row["month"], row["date"], row["value"], row.get("cumulative"), row.get("orders")])

    # Sheet 3: Forecast & Model Comparison
    ws_fc = wb.create_sheet("Forecast_and_Models")
    forecast = results.get("forecast", {})
    ws_fc.append(["Validation Method", forecast.get("validation_method")])
    ws_fc.append(["Best Model", forecast.get("best_model")])
    ws_fc.append(["Empirical Coverage (%)", forecast.get("empirical_coverage_pct")])
    ws_fc.append([])
    ws_fc.append(["Model", "MAE", "RMSE", "MAPE (%)", "Eval Points"])
    for cell in ws_fc[5]:
        cell.fill = header_fill
        cell.font = header_font
    for m_name, metrics in forecast.get("model_comparison", {}).items():
        ws_fc.append([m_name, metrics.get("MAE"), metrics.get("RMSE"), metrics.get("MAPE"), metrics.get("eval_points")])
    ws_fc.append([])
    ws_fc.append(["Forecast Month", "Predicted Value", "Lower 95%", "Upper 95%"])
    hdr_row = ws_fc.max_row
    for cell in ws_fc[hdr_row]:
        cell.fill = header_fill
        cell.font = header_font
    for pt in forecast.get("forecast_points", []):
        ws_fc.append([pt["month"], pt["forecast"], pt["lower_95"], pt["upper_95"]])

    # Sheet 4: Breakdowns
    ws_bd = wb.create_sheet("Breakdowns")
    ws_bd.append(["Dimension", "Name", "Revenue", "Cost", "Profit", "Orders", "Share (%)"])
    for cell in ws_bd[1]:
        cell.fill = header_fill
        cell.font = header_font
    for p in results.get("product_breakdown", []):
        ws_bd.append([results.get("product_column", "Product"), p["name"], p["revenue"], p["cost"], p["profit"], p["orders"], p["revenue_share_pct"]])
    for r in results.get("region_breakdown", []):
        ws_bd.append([results.get("region_column", "Region"), r["name"], r["revenue"], r["cost"], r["profit"], r["orders"], r["revenue_share_pct"]])

    # Sheet 5: Risk & Recommendations
    ws_rec = wb.create_sheet("Risk_Recommendations")
    ws_rec.append(["Type", "Title / Month", "Detail", "Metric / Z-Score"])
    for cell in ws_rec[1]:
        cell.fill = header_fill
        cell.font = header_font
    for a in results.get("risk", {}).get("anomalies", []):
        ws_rec.append(["Anomaly", a["month"], a["explanation"], a["z_score"]])
    for r in results.get("recommendations", []):
        ws_rec.append(["Recommendation", r["title"], r["detail"], r["metric_cited"]])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
