"""Tests for dataset ingestion and scanner profiling."""

import json

import pandas as pd

from backend.app.services.scanner import extract_planner_metadata, scan_dataframe
from backend.app.services.storage import load_dataframe_from_bytes


def test_scanner_detects_sales_kinds_and_quality(sample_paths):
    df = pd.read_csv(sample_paths["sales"])
    profile, mapping, quality, warnings = scan_dataframe(df, "Company_Sales.csv")

    assert profile["rows"] == len(df)
    assert profile["duplicates"] == 12
    assert profile["columns"]["Date"]["kind"] == "datetime"
    assert profile["columns"]["Revenue"]["kind"] == "numeric"
    assert profile["columns"]["Customer_ID"]["kind"] == "identifier"
    assert profile["columns"]["Product"]["kind"] == "categorical"
    assert mapping["date"] == "Date"
    assert mapping["revenue"] == "Revenue"
    assert mapping["cost"] == "Cost"
    assert mapping["product"] == "Product"
    assert mapping["region"] == "Region"
    assert mapping["customer_id"] == "Customer_ID"
    assert 0.0 < quality <= 100.0
    assert any(w["code"] == "DUPLICATE_ROWS" for w in warnings)


def test_scanner_metadata_contains_no_raw_rows(sample_paths):
    df = pd.read_csv(sample_paths["sales"])
    profile, mapping, _, _ = scan_dataframe(df, "Company_Sales.csv")
    metadata = extract_planner_metadata(profile, mapping)
    serialized = json.dumps(metadata)

    # Ensure raw customer IDs and top value arrays are absent from LLM metadata
    assert "CUST-0001" not in serialized
    assert "top_values" not in serialized
    assert set(metadata["columns"].keys()) == set(df.columns)


def test_scanner_supports_xlsx_and_json_and_unfamiliar_columns(tmp_path):
    records = [
        {"period_day": "2024-01-01", "gross_turnover": "1200.50", "item_group": "Alpha"},
        {"period_day": "2024-02-01", "gross_turnover": "1450.00", "item_group": "Beta"},
    ]
    json_bytes = json.dumps(records).encode("utf-8")
    df_json = load_dataframe_from_bytes(json_bytes, ".json")
    profile, mapping, _, _ = scan_dataframe(df_json, "custom.json")

    assert mapping["date"] == "period_day"
    assert mapping["revenue"] == "gross_turnover"
    assert profile["columns"]["item_group"]["kind"] == "categorical"

    xlsx_path = tmp_path / "sample.xlsx"
    df_json.to_excel(xlsx_path, index=False)
    df_xlsx = load_dataframe_from_bytes(xlsx_path.read_bytes(), ".xlsx")
    assert len(df_xlsx) == 2
