"""API integration tests for auth, admin settings, dataset upload, profiling, and planning."""

from io import BytesIO
import json
import zipfile

import pandas as pd


def _register_and_login(api_client, email: str, full_name: str, password: str = "StrongPass123!") -> tuple[dict, str]:
    reg = api_client.post(
        "/api/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert reg.status_code == 201, reg.text
    login = api_client.post("/api/auth/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    tokens = login.json()
    return reg.json(), tokens["access_token"]


def test_health_and_auth_lifecycle(api_client):
    health = api_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "healthy"

    admin_user, admin_token = _register_and_login(api_client, "admin@acme.test", "Admin User")
    assert admin_user["role"] == "admin"

    analyst_user, analyst_token = _register_and_login(api_client, "analyst@acme.test", "Analyst User")
    assert analyst_user["role"] == "analyst"

    me = api_client.get("/api/me", headers={"Authorization": f"Bearer {analyst_token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "analyst@acme.test"

    login_res = api_client.post("/api/auth/login", json={"email": "analyst@acme.test", "password": "StrongPass123!"})
    refresh = api_client.post("/api/auth/refresh", json={"refresh_token": login_res.json()["refresh_token"]})
    assert refresh.status_code == 200
    assert "access_token" in refresh.json()

    bad = api_client.post("/api/auth/login", json={"email": "analyst@acme.test", "password": "wrong-password"})
    assert bad.status_code == 401

    logs = api_client.get("/api/admin/audit-logs", headers={"Authorization": f"Bearer {admin_token}"})
    assert logs.status_code == 200
    actions = {entry["action"] for entry in logs.json()}
    assert {"auth.register", "auth.login"}.issubset(actions)

    cfg_upd = api_client.put(
        "/api/admin/settings",
        json={"default_forecast_horizon": 9},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert cfg_upd.status_code == 200
    assert cfg_upd.json()["default_forecast_horizon"] == 9


def test_dataset_upload_preview_mapping_plan_and_formats(api_client, sample_paths):
    _, token = _register_and_login(api_client, "owner@acme.test", "Dataset Owner")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. CSV upload (Company_Sales.csv)
    sales_bytes = sample_paths["sales"].read_bytes()
    up = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("Company_Sales.csv", sales_bytes, "text/csv")},
        data={"name": "Company Sales 2023-2025", "is_synthetic": "true"},
    )
    assert up.status_code == 201, up.text
    ds = up.json()
    ds_id = ds["id"]
    assert ds["row_count"] > 0
    assert ds["quality_score"] > 0
    assert ds["profile"]["column_mapping"]["revenue"] == "Revenue"

    # Search listing & paginated preview
    listed = api_client.get("/api/datasets?search=Sales", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == ds_id for item in listed.json())

    prev = api_client.get(f"/api/datasets/{ds_id}/preview?offset=5&limit=10", headers=headers)
    assert prev.status_code == 200
    assert len(prev.json()["rows"]) == 10
    assert prev.json()["offset"] == 5

    # Editable column mapping (override and explicitly unassign a role)
    cleared_map = {k: v for k, v in ds["profile"]["column_mapping"].items() if k != "region"}
    upd_map = api_client.put(
        f"/api/datasets/{ds_id}/column-mapping",
        headers=headers,
        json={"column_mapping": cleared_map},
    )
    assert upd_map.status_code == 200
    assert "region" not in upd_map.json()["column_mapping"]

    # Another org analyst can also edit mapping on shared synthetic datasets
    analyst2, token2 = _register_and_login(api_client, "analyst2@acme.test", "Second Analyst")
    assert analyst2["role"] == "analyst"
    upd_map_2 = api_client.put(
        f"/api/datasets/{ds_id}/column-mapping",
        headers={"Authorization": f"Bearer {token2}"},
        json={"column_mapping": {**cleared_map, "region": "Region"}},
    )
    assert upd_map_2.status_code == 200
    assert upd_map_2.json()["column_mapping"]["region"] == "Region"

    # Plan workflow via rule-based metadata planner
    plan = api_client.post(
        f"/api/datasets/{ds_id}/plan",
        headers=headers,
        json={"nl_prompt": "Show monthly sales trend, profit, anomaly risk, and 6-month forecast"},
    )
    assert plan.status_code == 200, plan.text
    plan_data = plan.json()
    assert plan_data["validation_ok"] is True
    assert "forecast" in plan_data["spec"]["nodes"]

    # 2. XLSX (multi-sheet with empty cover sheet), semicolon CSV, UTF-16 CSV, TSV & JSON uploads
    df_small = pd.DataFrame([
        {"Date": "2024-01-01", "Amount": 100.0, "Category": "A"},
        {"Date": "2024-02-01", "Amount": 120.0, "Category": "B"},
    ])
    xlsx_buf = BytesIO()
    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
        pd.DataFrame().to_excel(writer, sheet_name="EmptyCover", index=False)
        df_small.to_excel(writer, sheet_name="DataSheet", index=False)
    up_xlsx = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("multi_sheet.xlsx", xlsx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert up_xlsx.status_code == 201
    assert up_xlsx.json()["file_format"] == "xlsx"
    assert up_xlsx.json()["row_count"] == 2

    semi_csv = "Date;Amount;Category\n2024-01-01;150;Alpha\n2024-02-01;220;Beta\n".encode("utf-16")
    up_semi = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("eu_utf16.csv", semi_csv, "text/csv")},
    )
    assert up_semi.status_code == 201
    assert up_semi.json()["column_count"] == 3

    tsv_bytes = "Date\tAmount\tCategory\n2024-01-01\t90\tOne\n".encode("utf-8")
    up_tsv = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("data.tsv", tsv_bytes, "text/tab-separated-values")},
    )
    assert up_tsv.status_code == 201

    up_json = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("mini.json", json.dumps(df_small.to_dict(orient="records")).encode("utf-8"), "application/json")},
    )
    assert up_json.status_code == 201
    assert up_json.json()["file_format"] == "json"

    # Delete uploaded JSON dataset cleanly
    deleted = api_client.delete(f"/api/datasets/{up_json.json()['id']}", headers=headers)
    assert deleted.status_code == 204
    missing = api_client.get(f"/api/datasets/{up_json.json()['id']}", headers=headers)
    assert missing.status_code == 404


def _build_broken_dimension_xlsx() -> bytes:
    """Create a minimal OOXML .xlsx archive whose worksheet declares dimension A1:A1 despite 3 rows."""
    buf = BytesIO()
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Sales" sheetId="1" r:id="rId1"/></sheets>'
        '</workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    sheet1 = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<dimension ref="A1:A1"/>'
        '<sheetData>'
        '<row r="1">'
        '<c r="A1" t="inlineStr"><is><t>Date</t></is></c>'
        '<c r="B1" t="inlineStr"><is><t>Revenue</t></is></c>'
        '<c r="C1" t="inlineStr"><is><t>Region</t></is></c>'
        '</row>'
        '<row r="2">'
        '<c r="A2" t="inlineStr"><is><t>2024-01-01</t></is></c>'
        '<c r="B2"><v>100</v></c>'
        '<c r="C2" t="inlineStr"><is><t>North</t></is></c>'
        '</row>'
        '<row r="3">'
        '<c r="A3" t="inlineStr"><is><t>2024-02-01</t></is></c>'
        '<c r="B3"><v>250</v></c>'
        '<c r="C3" t="inlineStr"><is><t>South</t></is></c>'
        '</row>'
        '</sheetData>'
        '</worksheet>'
    )
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1)
    return buf.getvalue()


def test_resilient_upload_formats_ooxml_html_xls_banners_json_variants(api_client):
    from backend.app.services.storage import _read_ooxml_zip_direct

    _, token = _register_and_login(api_client, "parser@acme.test", "Format Parser")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. OOXML .xlsx with broken <dimension ref="A1:A1"/> and inlineStr cells
    broken_xlsx = _build_broken_dimension_xlsx()
    direct_df = _read_ooxml_zip_direct(broken_xlsx)
    assert list(direct_df.columns) == ["Date", "Revenue", "Region"]
    assert len(direct_df) == 2

    up_broken = api_client.post(
        "/api/datasets",
        headers=headers,
        files={
            "file": (
                "broken_dim.xlsx",
                broken_xlsx,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert up_broken.status_code == 201, up_broken.text
    assert up_broken.json()["row_count"] == 2
    assert up_broken.json()["column_count"] == 3

    # 2. HTML table disguised as .xls (common ERP export)
    html_xls = (
        "<html><body><table>"
        "<tr><th>Date</th><th>Revenue</th></tr>"
        "<tr><td>2024-01-01</td><td>500</td></tr>"
        "<tr><td>2024-02-01</td><td>750</td></tr>"
        "</table></body></html>"
    ).encode("utf-8")
    up_html_xls = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("erp_export.xls", html_xls, "application/vnd.ms-excel")},
    )
    assert up_html_xls.status_code == 201, up_html_xls.text
    assert up_html_xls.json()["file_format"] == "xls"
    assert up_html_xls.json()["row_count"] == 2
    assert up_html_xls.json()["column_count"] == 2

    # 3. Banner header + pipe-delimited CSV
    banner_pipe = (
        "ACME Quarterly Report\n"
        "Generated: 2026-01-01\n\n"
        "Date|Amount|Region\n"
        "2024-01-01|100|North\n"
        "2024-02-01|200|South\n"
    ).encode("utf-8")
    up_banner = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("banner_pipe.csv", banner_pipe, "text/csv")},
    )
    assert up_banner.status_code == 201, up_banner.text
    assert up_banner.json()["row_count"] == 2
    assert up_banner.json()["column_count"] == 3

    # 4. Wrapped JSON dict {"items": [...]}, single-object JSON dict, and .jsonl
    wrapped_json = json.dumps({
        "items": [
            {"Date": "2024-01-01", "Amount": 100},
            {"Date": "2024-02-01", "Amount": 200},
        ]
    }).encode("utf-8")
    up_wrapped = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("wrapped.json", wrapped_json, "application/json")},
    )
    assert up_wrapped.status_code == 201, up_wrapped.text
    assert up_wrapped.json()["row_count"] == 2

    single_json = json.dumps({"Date": "2024-03-01", "Amount": 300}).encode("utf-8")
    up_single = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("single.json", single_json, "application/json")},
    )
    assert up_single.status_code == 201, up_single.text
    assert up_single.json()["row_count"] == 1

    jsonl_bytes = (
        '{"Date": "2024-01-01", "Amount": 10}\n'
        '{"Date": "2024-02-01", "Amount": 20}\n'
    ).encode("utf-8")
    up_jsonl = api_client.post(
        "/api/datasets",
        headers=headers,
        files={"file": ("events.jsonl", jsonl_bytes, "application/x-ndjson")},
    )
    assert up_jsonl.status_code == 201, up_jsonl.text
    assert up_jsonl.json()["row_count"] == 2
