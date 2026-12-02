"""Unit tests for all individual analytics nodes and scenario formulas."""

import pandas as pd

from backend.app.analytics.cleaning import node_clean, node_validate
from backend.app.analytics.customers import node_customer_segmentation, node_retention
from backend.app.analytics.descriptive import (
    node_monthly_revenue,
    node_profit,
    node_regional,
    node_top_products,
    node_trends,
)
from backend.app.analytics.reporting import DISCLAIMER, node_report
from backend.app.analytics.risk import node_risk
from backend.app.analytics.scenarios import simulate_scenario
from backend.app.analytics.visualization import node_charts


def test_cleaning_and_descriptive_growth_formula(tmp_path):
    csv_path = tmp_path / "mini.csv"
    df = pd.DataFrame([
        {"dt": "2024-01-01", "amt": 10.0, "exp": 6.0, "cat": "A", "mkt": "North"},
        {"dt": "2024-02-01", "amt": 12.0, "exp": 7.0, "cat": "A", "mkt": "North"},
    ])
    df.to_csv(csv_path, index=False)

    state = {
        "run_id": "unit-mini",
        "dataset_path": str(csv_path),
        "cleaned_path": str(tmp_path / "cleaned.csv"),
        "file_format": "csv",
        "column_mapping": {"date": "dt", "revenue": "amt", "cost": "exp", "product": "cat", "region": "mkt"},
        "charts_dir": str(tmp_path / "charts"),
        "results": {},
        "log": [],
        "warnings": [],
    }
    state.update(node_validate(state))
    state.update(node_clean(state))
    state.update(node_monthly_revenue(state))
    assert state["results"]["kpis"]["mom_growth_pct"] == 20.0

    state.update(node_profit(state))
    assert state["results"]["kpis"]["total_revenue"] == 22.0
    assert state["results"]["kpis"]["total_cost"] == 13.0
    assert state["results"]["kpis"]["total_profit"] == 9.0

    state.update(node_top_products(state))
    assert state["results"]["product_breakdown"][0]["name"] == "A"

    state.update(node_regional(state))
    assert state["results"]["region_breakdown"][0]["name"] == "North"

    state.update(node_trends(state))
    state.update(node_risk(state))
    state.update(node_charts(state))
    state.update(node_report(state))
    assert state["results"]["disclaimer"] == DISCLAIMER

    scenario = simulate_scenario(state["results"], expense_change_pct=10.0)
    assert scenario["projected"]["cost"] == 14.3
    assert scenario["projected"]["profit"] == 7.7


def test_sales_cleaning_and_customer_nodes(sample_paths, tmp_path):
    state = {
        "run_id": "unit-sales",
        "dataset_path": str(sample_paths["sales"]),
        "cleaned_path": str(tmp_path / "cleaned_sales.csv"),
        "file_format": "csv",
        "column_mapping": {},
        "charts_dir": str(tmp_path / "charts"),
        "results": {},
        "log": [],
        "warnings": [],
    }
    state.update(node_validate(state))
    state.update(node_clean(state))
    assert state["results"]["cleaning"]["remaining_missing_cells"] == 0
    assert state["results"]["cleaning"]["clean_rows"] == state["results"]["validation"]["raw_rows"] - 12

    state.update(node_customer_segmentation(state))
    segs = state["results"]["customer_segments"]["segments"]
    assert len(segs) >= 2
    assert sum(s["customer_count"] for s in segs) == state["results"]["customer_segments"]["total_customers"]

    state.update(node_retention(state))
    ret = state["results"]["retention"]
    assert 0.0 <= ret["repeat_rate_pct"] <= 100.0
    assert len(ret["cohorts"]) > 0


def test_risk_detects_finance_anomaly(sample_paths, tmp_path):
    state = {
        "run_id": "unit-fin",
        "dataset_path": str(sample_paths["finance"]),
        "cleaned_path": str(tmp_path / "cleaned_fin.csv"),
        "file_format": "csv",
        "column_mapping": {},
        "results": {},
        "log": [],
        "warnings": [],
    }
    state.update(node_validate(state))
    state.update(node_clean(state))
    state.update(node_monthly_revenue(state))
    state.update(node_trends(state))
    state.update(node_risk(state))

    anomalies = state["results"]["risk"]["anomalies"]
    assert any(a["month"] == "2024-02" for a in anomalies)
