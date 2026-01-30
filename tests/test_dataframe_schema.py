"""Unit tests for runtime.dataframe_schema."""

import pandas as pd
import pytest

from runtime.dataframe_schema import (
    ColumnSchema,
    DataFrameSchema,
    validate_dataframe,
    validate_dataframe_inputs,
)


def test_column_schema_model():
    """ColumnSchema and DataFrameSchema serialize to dict."""
    col = ColumnSchema(name="date", dtype="datetime64[ns]", description="Trade date", optional=False)
    assert col.name == "date"
    assert col.dtype == "datetime64[ns]"
    schema = DataFrameSchema(name="prices", description="Price series", columns=[col])
    assert schema.name == "prices"
    assert len(schema.columns) == 1
    d = schema.model_dump()
    assert d["name"] == "prices"
    assert d["columns"][0]["name"] == "date"


def test_validate_dataframe_empty_list():
    """Empty list is valid (no required columns)."""
    schema = DataFrameSchema(name="x", description="", columns=[])
    errs = validate_dataframe([], schema)
    assert errs == []


def test_validate_dataframe_missing_column():
    """Missing required column returns error."""
    schema = DataFrameSchema(
        name="prices",
        description="",
        columns=[ColumnSchema(name="date", dtype="object", description="", optional=False)],
    )
    df = pd.DataFrame([{"symbol": "A"}])
    errs = validate_dataframe(df, schema)
    assert len(errs) >= 1
    assert any(e.get("code") == "MISSING_COLUMN" for e in errs)


def test_validate_dataframe_has_required_columns():
    """DataFrame with required columns passes."""
    schema = DataFrameSchema(
        name="prices",
        description="",
        columns=[
            ColumnSchema(name="date", dtype="object", description="", optional=False),
            ColumnSchema(name="symbol", dtype="object", description="", optional=False),
        ],
    )
    df = pd.DataFrame([{"date": "2024-01-01", "symbol": "A"}])
    errs = validate_dataframe(df, schema)
    assert errs == []


def test_validate_dataframe_inputs():
    """validate_dataframe_inputs runs schema validation on input dict."""
    schema = DataFrameSchema(
        name="prices",
        description="",
        columns=[ColumnSchema(name="date", dtype="object", description="", optional=False)],
    )
    inputs = {"prices": [{"symbol": "A"}]}  # missing date
    schemas = {"prices": schema}
    errs = validate_dataframe_inputs(inputs, schemas)
    assert len(errs) >= 1
    assert all(e.get("field") == "prices" for e in errs)


def test_to_document_text():
    """to_document_text produces rich text for ChromaDB."""
    schema = DataFrameSchema(
        name="prices",
        description="Time series of security prices",
        columns=[
            ColumnSchema(name="date", dtype="datetime64[ns]", description="Trade date", optional=False),
            ColumnSchema(name="symbol", dtype="object", description="Ticker", optional=False),
        ],
    )
    text = schema.to_document_text("output", "DataIngestion", "prices")
    assert "DataIngestion" in text
    assert "output" in text
    assert "prices" in text
    assert "Time series" in text
    assert "date" in text and "symbol" in text
