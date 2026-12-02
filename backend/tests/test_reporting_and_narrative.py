"""Unit & integration tests for verified narrative reporting, PDF/XLSX/HTML exports, and scenarios."""

from io import BytesIO
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image

from backend.app.analytics.reporting import verify_llm_narrative_numbers
from backend.app.analytics.scenarios import simulate_scenario
from backend.app.services.reporting.html_report import build_html_report
from backend.app.services.reporting.narrative import (
    build_deterministic_narrative,
    generate_executive_narrative,
)
from backend.app.services.reporting.pdf_report import build_pdf_report_bytes
from backend.app.services.reporting.xlsx_report import build_xlsx_report_bytes


def _sample_results(chart_path: Path) -> dict:
    return {
        "kpis": {
            "total_records": 120,
            "months_covered": 12,
            "total_revenue": 1200000.0,
            "total_cost": 720000.0,
            "total_profit": 480000.0,
            "profit_margin_pct": 40.0,
        },
        "monthly_series": [
            {"month": "2025-01", "date": "2025-01-01", "value": 100000.0, "cumulative": 100000.0, "orders": 10},
            {"month": "2025-02", "date": "2025-02-01", "value": 110000.0, "cumulative": 210000.0, "orders": 12},
        ],
        "trends": {"yoy_growth_pct": 14.5, "linear_slope_per_month": 4200.0},
        "forecast": {
            "validation_method": "rolling_origin",
            "horizon": 3,
            "best_model": "HoltWinters",
            "empirical_coverage_pct": 94.0,
            "model_comparison": {
                "HoltWinters": {"MAE": 3200.0, "RMSE": 4100.0, "MAPE": 2.9, "eval_points": 6},
            },
            "forecast_points": [
                {"month": "2025-03", "date": "2025-03-01", "forecast": 115000.0, "lower_95": 106964.0, "upper_95": 123036.0},
                {"month": "2025-04", "date": "2025-04-01", "forecast": 120000.0, "lower_95": 111964.0, "upper_95": 128036.0},
            ],
            "forecast_total": 235000.0,
        },
        "product_breakdown": [
            {"name": "Cloud Suite", "revenue": 700000.0, "cost": 400000.0, "profit": 300000.0, "orders": 70, "revenue_share_pct": 58.3},
        ],
        "region_breakdown": [
            {"name": "North", "revenue": 800000.0, "cost": 460000.0, "profit": 340000.0, "orders": 80, "revenue_share_pct": 66.7},
        ],
        "risk": {"anomaly_count": 0, "anomalies": []},
        "recommendations": [
            {"title": "Expand Cloud Suite", "detail": "Cloud contributes 58.3% share.", "metric_cited": "58.3%", "priority": "medium"},
        ],
        "charts_config": [{"id": "forecast", "title": "Revenue Forecast Chart", "path": str(chart_path)}],
    }


def test_narrative_grounding_rejects_hallucinations_and_falls_back(tmp_path, monkeypatch):
    chart_file = tmp_path / "forecast.png"
    Image.new("RGB", (200, 100), color="white").save(chart_file)
    res = _sample_results(chart_file)

    assert verify_llm_narrative_numbers("Revenue reached 1,200,000.00 with HoltWinters MAE 3,200.00.", res) is True
    assert verify_llm_narrative_numbers("Revenue miraculously jumped by 999,888.", res) is False

    class FakeHallucinatingLLM:
        provider_name = "mock"

        def is_configured(self) -> bool:
            return True

        def generate_text(self, system_prompt: str, user_prompt: str, timeout: int = 20) -> str:
            return "Profit tripled to 888,777 in Q9."

    monkeypatch.setattr("backend.app.services.reporting.narrative.get_llm_provider", lambda _=None: FakeHallucinatingLLM())
    narrative = generate_executive_narrative("Sales.csv", res)
    expected = build_deterministic_narrative("Sales.csv", res)
    assert narrative == expected
    assert "888,777" not in narrative
    assert "1,200,000.00" in narrative


def test_pdf_xlsx_html_exports_and_scenarios(tmp_path):
    chart_file = tmp_path / "forecast.png"
    Image.new("RGB", (240, 120), color="#f1f5f9").save(chart_file)
    res = _sample_results(chart_file)
    narrative = build_deterministic_narrative("Company Sales", res)
    spec = {"nodes": ["validate", "clean", "forecast", "report"], "edges": []}

    pdf_bytes = build_pdf_report_bytes(
        dataset_name="Company Sales",
        run_id="run-001",
        planner_used="rule_based",
        spec=spec,
        profile={"rows": 120, "column_count": 6, "quality_score": 98.5, "date_range": {"start": "2024-03-01", "end": "2025-02-01"}},
        results=res,
        narrative=narrative,
    )
    assert pdf_bytes[:4] == b"%PDF"
    assert len(pdf_bytes) > 2500

    xlsx_bytes = build_xlsx_report_bytes(
        dataset_name="Company Sales",
        run_id="run-001",
        planner_used="rule_based",
        results=res,
    )
    wb = load_workbook(BytesIO(xlsx_bytes))
    assert "Summary_KPIs" in wb.sheetnames
    assert wb["Forecast_and_Models"]["B2"].value == "HoltWinters"

    html = build_html_report(
        dataset_name="Company <script>Sales</script>",
        run_id="run-001",
        planner_used="rule_based",
        spec=spec,
        results=res,
        narrative=narrative,
    )
    assert "<script>Sales</script>" not in html
    assert "&lt;script&gt;Sales&lt;/script&gt;" in html
    assert "data:image/png;base64," in html

    scen = simulate_scenario(res, revenue_change_pct=20.0, expense_change_pct=-10.0)
    assert scen["projected"]["revenue"] == 1440000.0
    assert scen["projected"]["cost"] == 648000.0
    assert scen["projected"]["profit"] == 792000.0
