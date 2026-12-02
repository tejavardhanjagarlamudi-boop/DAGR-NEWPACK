"""Tests for metadata-only AI planner, retry logic, and rule-based fallback."""

import json

import pandas as pd

from backend.app.ai.planner import build_planner_prompt, plan_workflow
from backend.app.services.scanner import scan_dataframe
from backend.app.workflows.validator import validate_spec


def test_planner_adapts_across_three_dataset_shapes(sample_paths):
    sales_df = pd.read_csv(sample_paths["sales"])
    fin_df = pd.read_csv(sample_paths["finance"])
    cust_df = pd.read_csv(sample_paths["customers"])

    sales_prof, sales_map, _, _ = scan_dataframe(sales_df, "Company_Sales.csv")
    fin_prof, fin_map, _, _ = scan_dataframe(fin_df, "Company_Finance.csv")
    cust_prof, cust_map, _, _ = scan_dataframe(cust_df, "Company_Customers.csv")

    sales_plan = plan_workflow(sales_prof, column_mapping=sales_map)
    fin_plan = plan_workflow(fin_prof, column_mapping=fin_map)
    cust_plan = plan_workflow(cust_prof, column_mapping=cust_map)

    assert sales_plan.planner_used == "rule_based"
    assert validate_spec(sales_plan.spec).valid
    assert validate_spec(fin_plan.spec).valid
    assert validate_spec(cust_plan.spec).valid

    # Three distinct workflows tailored to column shapes
    assert "top_products" in sales_plan.spec["nodes"]
    assert "customer_segmentation" in sales_plan.spec["nodes"]
    assert "top_products" not in fin_plan.spec["nodes"]
    assert "customer_segmentation" not in fin_plan.spec["nodes"]
    assert "profit" in fin_plan.spec["nodes"]
    assert "profit" not in cust_plan.spec["nodes"]
    assert "customer_segmentation" in cust_plan.spec["nodes"]
    assert "retention" in cust_plan.spec["nodes"]


def test_planner_rejects_unsafe_llm_and_falls_back(sample_paths):
    sales_df = pd.read_csv(sample_paths["sales"])
    prof, mapping, _, _ = scan_dataframe(sales_df, "Company_Sales.csv")

    calls = {"count": 0}

    def malicious_llm(prompt: str) -> str:
        calls["count"] += 1
        assert "CUST-" not in prompt
        return json.dumps({
            "nodes": ["validate", "clean", "os_system", "report"],
            "edges": [["validate", "clean"], ["clean", "os_system"], ["os_system", "report"]],
        })

    out = plan_workflow(prof, column_mapping=mapping, llm_callable=malicious_llm)
    assert calls["count"] == 2  # initial try + 1 retry
    assert out.planner_used == "rule_based"
    assert "os_system" not in out.spec["nodes"]
    assert validate_spec(out.spec).valid


def test_planner_retries_once_and_accepts_fixed_llm_output(sample_paths):
    fin_df = pd.read_csv(sample_paths["finance"])
    prof, mapping, _, _ = scan_dataframe(fin_df, "Company_Finance.csv")

    attempts = {"n": 0}

    def recovering_llm(_prompt: str) -> str:
        attempts["n"] += 1
        if attempts["n"] == 1:
            return "not valid json"
        return json.dumps({
            "nodes": ["validate", "clean", "monthly_revenue", "forecast", "charts", "report"],
            "edges": [
                ["validate", "clean"],
                ["clean", "monthly_revenue"],
                ["monthly_revenue", "forecast"],
                ["forecast", "charts"],
                ["charts", "report"],
            ],
        })

    out = plan_workflow(prof, column_mapping=mapping, llm_callable=recovering_llm)
    assert attempts["n"] == 2
    assert out.planner_used == "llm:custom"
    assert out.spec["nodes"] == ["validate", "clean", "monthly_revenue", "forecast", "charts", "report"]
    assert build_planner_prompt({"columns": {}}) != ""
