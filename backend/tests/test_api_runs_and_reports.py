"""API integration tests for workflow execution, SSE events, live filters, Q&A, scenarios, reports, and share links."""

from io import BytesIO
import time

from openpyxl import load_workbook


def _setup_admin_and_sales_dataset(api_client, sample_paths) -> tuple[str, dict, str]:
    api_client.post(
        "/api/auth/register",
        json={"email": "lead@acme.test", "full_name": "Lead Analyst", "password": "StrongPass123!"},
    )
    token = api_client.post(
        "/api/auth/login",
        json={"email": "lead@acme.test", "password": "StrongPass123!"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    up = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("Company_Sales.csv", sample_paths["sales"].read_bytes(), "text/csv")},
    )
    assert up.status_code == 201
    ds_id = up.json()["id"]

    plan = api_client.post(f"/api/datasets/{ds_id}/plan", headers=headers, json={})
    assert plan.status_code == 200
    return ds_id, plan.json()["spec"], token


def _wait_for_run(api_client, run_id: str, headers: dict, timeout_s: float = 30.0) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        resp = api_client.get(f"/api/runs/{run_id}", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        if data["status"] in ("completed", "failed", "cancelled"):
            return data
        time.sleep(0.2)
    raise AssertionError(f"Run {run_id} did not reach terminal state within {timeout_s}s")


def test_full_run_sse_filters_qa_scenario_reports_and_share(api_client, sample_paths):
    ds_id, spec, token = _setup_admin_and_sales_dataset(api_client, sample_paths)
    headers = {"Authorization": f"Bearer {token}"}

    # Registry & validation endpoints
    reg = api_client.get("/api/workflows/registry", headers=headers)
    assert reg.status_code == 200
    assert any(n["id"] == "forecast" for n in reg.json())

    bad_val = api_client.post(
        "/api/workflows/validate",
        headers=headers,
        json={"nodes": ["validate", "evil_exec"], "edges": [["validate", "evil_exec"]]},
    )
    assert bad_val.status_code == 200
    assert bad_val.json()["ok"] is False

    # Start background run
    start = api_client.post(
        "/api/runs",
        headers=headers,
        json={"dataset_id": ds_id, "spec": spec, "horizon": 6, "planner_used": "rule_based"},
    )
    assert start.status_code == 201, start.text
    run_id = start.json()["id"]

    completed = _wait_for_run(api_client, run_id, headers)
    assert completed["status"] == "completed", completed.get("error_message")
    assert len(completed["events"]) > 0

    # SSE event stream emits node_event and done
    with api_client.stream("GET", f"/api/runs/{run_id}/events?token={token}") as sse:
        assert sse.status_code == 200
        body = "".join(sse.iter_text())
        assert "event: node_event" in body
        assert "event: done" in body

    # Unfiltered results & live filtered results
    res = api_client.get(f"/api/runs/{run_id}/results", headers=headers)
    assert res.status_code == 200
    res_data = res.json()["results"]
    total_rev = res_data["kpis"]["total_revenue"]
    first_product = res_data["product_breakdown"][0]["name"]

    filtered = api_client.get(
        f"/api/runs/{run_id}/results",
        params={"product": first_product, "start_date": "2024-01-01", "end_date": "2024-12-31"},
        headers=headers,
    )
    assert filtered.status_code == 200
    filtered_res = filtered.json()["results"]
    assert 0 < filtered_res["kpis"]["total_revenue"] < total_rev
    assert filtered_res["applied_filters"]["product"] == first_product

    # Chart image route
    chart_ok = api_client.get(f"/api/runs/{run_id}/charts/forecast?token={token}")
    assert chart_ok.status_code == 200
    assert chart_ok.content[:8] == b"\x89PNG\r\n\x1a\n"
    chart_bad = api_client.get(f"/api/runs/{run_id}/charts/unknown_chart?token={token}")
    assert chart_bad.status_code == 404

    # Grounded Q&A
    qa = api_client.post(
        f"/api/runs/{run_id}/ask",
        headers=headers,
        json={"question": "What is the best forecast model, total revenue, and top product?"},
    )
    assert qa.status_code == 200
    assert qa.json()["grounded_only"] is True
    assert res_data["forecast"]["best_model"] in qa.json()["answer"]

    # Deterministic scenario simulation
    scen = api_client.post(
        f"/api/runs/{run_id}/scenario",
        headers=headers,
        json={"revenue_change_pct": 10.0, "expense_change_pct": -5.0},
    )
    assert scen.status_code == 200
    scen_data = scen.json()
    assert abs(scen_data["projected"]["revenue"] - round(scen_data["baseline"]["revenue"] * 1.10, 2)) < 0.05
    assert scen_data["projected"]["profit"] > scen_data["baseline"]["profit"]

    # Export PDF, XLSX, HTML reports
    pdf_resp = api_client.get(f"/api/runs/{run_id}/report?format=pdf&token={token}")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content[:4] == b"%PDF"

    xlsx_resp = api_client.get(f"/api/runs/{run_id}/report?format=xlsx&token={token}")
    assert xlsx_resp.status_code == 200
    wb = load_workbook(BytesIO(xlsx_resp.content))
    assert {"Summary_KPIs", "Actual_Monthly", "Forecast_and_Models", "Breakdowns", "Risk_Recommendations"}.issubset(
        set(wb.sheetnames)
    )

    html_resp = api_client.get(f"/api/runs/{run_id}/report?format=html&token={token}")
    assert html_resp.status_code == 200
    assert "Company_Sales" in html_resp.text
    assert res_data["forecast"]["best_model"] in html_resp.text

    # Read-only share link works without auth
    share = api_client.post(f"/api/runs/{run_id}/share", headers=headers)
    assert share.status_code == 201
    share_token = share.json()["token"]
    public_view = api_client.get(f"/api/share/{share_token}")
    assert public_view.status_code == 200
    assert public_view.json()["run_id"] == run_id
    assert public_view.json()["results"]["kpis"]["total_revenue"] == total_rev


def test_synthetic_sample_runs_visible_to_org_analysts_while_private_runs_isolated(api_client, sample_paths):
    from backend.app.db.session import get_session_factory
    from backend.app.models.dataset import Dataset

    admin_ds_id, spec, admin_token = _setup_admin_and_sales_dataset(api_client, sample_paths)
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # Upload a second dataset that remains private (is_synthetic=False)
    priv_up = api_client.post(
        "/api/datasets",
        headers=admin_headers,
        files={"file": ("Private_Sales.csv", sample_paths["sales"].read_bytes(), "text/csv")},
    )
    assert priv_up.status_code == 201
    priv_ds_id = priv_up.json()["id"]
    priv_spec = api_client.post(f"/api/datasets/{priv_ds_id}/plan", headers=admin_headers, json={}).json()["spec"]

    # Mark first dataset as shared synthetic org sample
    with get_session_factory()() as db:
        ds = db.get(Dataset, admin_ds_id)
        assert ds is not None
        ds.is_synthetic = True
        db.commit()

    syn_start = api_client.post(
        "/api/runs",
        headers=admin_headers,
        json={"dataset_id": admin_ds_id, "spec": spec, "horizon": 3, "planner_used": "rule_based"},
    )
    assert syn_start.status_code == 201
    syn_run_id = syn_start.json()["id"]

    priv_start = api_client.post(
        "/api/runs",
        headers=admin_headers,
        json={"dataset_id": priv_ds_id, "spec": priv_spec, "horizon": 3, "planner_used": "rule_based"},
    )
    assert priv_start.status_code == 201
    priv_run_id = priv_start.json()["id"]

    assert _wait_for_run(api_client, syn_run_id, admin_headers)["status"] == "completed"
    assert _wait_for_run(api_client, priv_run_id, admin_headers)["status"] == "completed"

    # Register non-admin org peer analyst
    reg = api_client.post(
        "/api/auth/register",
        json={"email": "peer@acme.test", "full_name": "Peer Analyst", "password": "StrongPass123!"},
    )
    assert reg.status_code == 201
    assert reg.json()["role"] == "analyst"
    peer_token = api_client.post(
        "/api/auth/login",
        json={"email": "peer@acme.test", "password": "StrongPass123!"},
    ).json()["access_token"]
    peer_headers = {"Authorization": f"Bearer {peer_token}"}

    # List returns shared synthetic run, but isolates private run
    listed = api_client.get("/api/runs", headers=peer_headers)
    assert listed.status_code == 200
    listed_ids = {r["id"] for r in listed.json()}
    assert syn_run_id in listed_ids
    assert priv_run_id not in listed_ids

    # Non-owner peer can read shared synthetic run results and export PDF
    assert api_client.get(f"/api/runs/{syn_run_id}", headers=peer_headers).status_code == 200
    assert api_client.get(f"/api/runs/{syn_run_id}/results", headers=peer_headers).status_code == 200
    assert api_client.get(f"/api/runs/{syn_run_id}/report?format=pdf&token={peer_token}").status_code == 200

    # Non-owner peer cannot cancel admin's shared synthetic run, and cannot access private run
    assert api_client.post(f"/api/runs/{syn_run_id}/cancel", headers=peer_headers).status_code == 403
    assert api_client.get(f"/api/runs/{priv_run_id}", headers=peer_headers).status_code == 403
    assert api_client.get(f"/api/runs/{priv_run_id}/results", headers=peer_headers).status_code == 403
