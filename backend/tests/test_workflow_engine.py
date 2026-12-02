"""Integration tests for LangGraph workflow engine, checkpointing, conditional routing, and node events."""

import pandas as pd

from backend.app.ai.planner import plan_workflow
from backend.app.services.scanner import scan_dataframe
from backend.app.workflows.engine import execute_workflow


def test_langgraph_executes_three_dataset_shapes_with_checkpoints(sample_paths, isolated_env):
    cp_db = str(isolated_env / "langgraph_cp.db")
    charts_dir = str(isolated_env / "charts")

    for key in ("sales", "finance", "customers"):
        csv_path = sample_paths[key]
        df = pd.read_csv(csv_path)
        prof, mapping, _, _ = scan_dataframe(df, csv_path.name)
        plan = plan_workflow(prof, column_mapping=mapping)

        events = []

        def on_event(node_name, status, duration_ms, message, payload):
            events.append((node_name, status, duration_ms, message))

        out = execute_workflow(
            plan.spec,
            run_id=f"run-{key}",
            dataset_path=str(csv_path),
            file_format="csv",
            column_mapping=mapping,
            horizon=6,
            thread_id=f"thread-{key}",
            checkpoint_db_path=cp_db,
            charts_dir=charts_dir,
            on_event=on_event,
        )

        assert out["status"] == "completed"
        res = out["results"]
        assert res["checkpoint_thread_id"] == f"thread-{key}"
        assert res["checkpoint_next"] == []
        assert len(res["execution_log"]) == len(plan.spec["nodes"])
        assert "forecast" in res
        assert len(res["forecast"]["forecast_points"]) == 6
        assert any(status == "completed" for _, status, _, _ in events)


def test_conditional_edge_stops_when_no_usable_revenue(tmp_path):
    bad_csv = tmp_path / "no_rev.csv"
    pd.DataFrame([
        {"Date": "2024-01-01", "Revenue": None},
        {"Date": "2024-02-01", "Revenue": None},
    ]).to_csv(bad_csv, index=False)

    spec = {
        "nodes": ["validate", "clean", "monthly_revenue", "forecast", "charts", "report"],
        "edges": [
            ["validate", "clean"],
            ["clean", "monthly_revenue"],
            ["monthly_revenue", "forecast"],
            ["forecast", "charts"],
            ["charts", "report"],
        ],
    }

    out = execute_workflow(
        spec,
        run_id="run-empty-rev",
        dataset_path=str(bad_csv),
        file_format="csv",
        column_mapping={"date": "Date", "revenue": "Revenue"},
        checkpoint_db_path=":memory:",
        charts_dir=str(tmp_path / "charts"),
    )

    executed_nodes = [line.split(":")[0] for line in out["log"]]
    assert executed_nodes == ["validate", "clean"]
    assert "forecast" not in out["results"]
