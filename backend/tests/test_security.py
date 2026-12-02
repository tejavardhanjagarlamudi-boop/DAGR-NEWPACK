"""Security, RBAC, ownership, upload validation, JWT, and rate-limit tests."""

import time


def _register_and_login(api_client, email: str, full_name: str) -> tuple[dict, str]:
    reg = api_client.post(
        "/api/auth/register",
        json={"email": email, "full_name": full_name, "password": "StrongPass123!"},
    )
    assert reg.status_code == 201
    tok = api_client.post("/api/auth/login", json={"email": email, "password": "StrongPass123!"}).json()["access_token"]
    return reg.json(), tok


def test_rbac_and_ownership_isolation(api_client, sample_paths):
    _, admin_tok = _register_and_login(api_client, "admin@sec.test", "Admin")
    analyst_a, tok_a = _register_and_login(api_client, "a@sec.test", "Analyst A")
    _, tok_b = _register_and_login(api_client, "b@sec.test", "Analyst B")
    viewer_user, tok_viewer = _register_and_login(api_client, "viewer@sec.test", "Viewer User")

    # Demote viewer_user to viewer role via admin
    demote = api_client.patch(
        f"/api/admin/users/{viewer_user['id']}",
        headers={"Authorization": f"Bearer {admin_tok}"},
        json={"role": "viewer"},
    )
    assert demote.status_code == 200
    assert demote.json()["role"] == "viewer"

    # Unauthenticated blocked
    assert api_client.get("/api/datasets").status_code == 401
    assert api_client.get("/api/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    # Non-admin blocked from /api/admin/users and audit logs
    assert api_client.get("/api/admin/users", headers={"Authorization": f"Bearer {tok_a}"}).status_code == 403
    assert api_client.get("/api/admin/audit-logs", headers={"Authorization": f"Bearer {tok_viewer}"}).status_code == 403

    # Viewer blocked from uploading or running
    sales_bytes = sample_paths["sales"].read_bytes()
    v_up = api_client.post(
        "/api/datasets",
        headers={"Authorization": f"Bearer {tok_viewer}"},
        files={"file": ("Sales.csv", sales_bytes, "text/csv")},
    )
    assert v_up.status_code == 403

    # Analyst A uploads private non-synthetic dataset
    a_up = api_client.post(
        "/api/datasets",
        headers={"Authorization": f"Bearer {tok_a}"},
        files={"file": ("Private_Sales.csv", sales_bytes, "text/csv")},
        data={"is_synthetic": "false"},
    )
    assert a_up.status_code == 201
    ds_id = a_up.json()["id"]

    # Analyst B cannot read, map, plan, or delete Analyst A's private dataset
    assert api_client.get(f"/api/datasets/{ds_id}", headers={"Authorization": f"Bearer {tok_b}"}).status_code == 403
    assert api_client.post(f"/api/datasets/{ds_id}/plan", headers={"Authorization": f"Bearer {tok_b}"}, json={}).status_code == 403
    assert api_client.delete(f"/api/datasets/{ds_id}", headers={"Authorization": f"Bearer {tok_b}"}).status_code == 403

    # Admin in same org CAN inspect Analyst A's dataset
    assert api_client.get(f"/api/datasets/{ds_id}", headers={"Authorization": f"Bearer {admin_tok}"}).status_code == 200

    # Analyst A starts a run and Analyst B cannot read results or cancel it
    plan = api_client.post(f"/api/datasets/{ds_id}/plan", headers={"Authorization": f"Bearer {tok_a}"}, json={}).json()
    run = api_client.post(
        "/api/runs",
        headers={"Authorization": f"Bearer {tok_a}"},
        json={"dataset_id": ds_id, "spec": plan["spec"], "horizon": 6},
    )
    assert run.status_code == 201
    run_id = run.json()["id"]

    assert api_client.get(f"/api/runs/{run_id}", headers={"Authorization": f"Bearer {tok_b}"}).status_code == 403
    assert api_client.post(f"/api/runs/{run_id}/cancel", headers={"Authorization": f"Bearer {tok_viewer}"}).status_code == 403

    # Wait for run completion cleanly before tmp_path teardown
    for _ in range(100):
        status_val = api_client.get(f"/api/runs/{run_id}", headers={"Authorization": f"Bearer {tok_a}"}).json()["status"]
        if status_val in ("completed", "failed", "cancelled"):
            break
        time.sleep(0.15)


def test_upload_validation_rejects_bad_files(api_client):
    _, tok = _register_and_login(api_client, "uploader@sec.test", "Uploader")
    headers = {"Authorization": f"Bearer {tok}"}

    exe = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert exe.status_code == 400

    empty = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty.status_code == 400

    corrupt_xlsx = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("bad.xlsx", b"not a zip workbook", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert corrupt_xlsx.status_code == 400


def test_oversized_upload_returns_413_and_cancel_run(isolated_env, monkeypatch, api_client, sample_paths):
    monkeypatch.setenv("MAX_UPLOAD_SIZE_MB", "1")
    from backend.app.core.config import get_settings

    get_settings.cache_clear()
    _, tok = _register_and_login(api_client, "size@sec.test", "Size Test")
    headers = {"Authorization": f"Bearer {tok}"}

    too_big = b"Date,Revenue\n" + (b"2024-01-01,100.0\n" * 80000)
    resp = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("big.csv", too_big, "text/csv")},
    )
    assert resp.status_code == 413

    up = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("Sales.csv", sample_paths["sales"].read_bytes(), "text/csv")},
    )
    ds_id = up.json()["id"]
    plan = api_client.post(f"/api/datasets/{ds_id}/plan", headers=headers, json={}).json()
    run = api_client.post(
        "/api/runs",
        headers=headers,
        json={"dataset_id": ds_id, "spec": plan["spec"], "horizon": 6},
    )
    run_id = run.json()["id"]
    cancel = api_client.post(f"/api/runs/{run_id}/cancel", headers=headers)
    assert cancel.status_code == 200
    for _ in range(100):
        st = api_client.get(f"/api/runs/{run_id}", headers=headers).json()["status"]
        if st in ("completed", "failed", "cancelled"):
            break
        time.sleep(0.15)
    assert st in ("cancelled", "completed")


def test_ai_rate_limit_enforced(isolated_env, monkeypatch, sample_paths):
    monkeypatch.setenv("LLM_RATE_LIMIT_PER_MINUTE", "2")
    from fastapi.testclient import TestClient

    from backend.app.api import deps as deps_mod
    from backend.app.core.config import get_settings
    from backend.app.main import create_app

    get_settings.cache_clear()
    deps_mod._ai_rate_limiter = None

    with TestClient(create_app()) as client:
        _, tok = _register_and_login(client, "rl@sec.test", "Rate Test")
        headers = {"Authorization": f"Bearer {tok}"}
        up = client.post(
            "/api/datasets",
            headers=headers,
            files={"file": ("Sales.csv", sample_paths["sales"].read_bytes(), "text/csv")},
        )
        ds_id = up.json()["id"]

        assert client.post(f"/api/datasets/{ds_id}/plan", headers=headers, json={}).status_code == 200
        assert client.post(f"/api/datasets/{ds_id}/plan", headers=headers, json={}).status_code == 200
        limited = client.post(f"/api/datasets/{ds_id}/plan", headers=headers, json={})
        assert limited.status_code == 429
