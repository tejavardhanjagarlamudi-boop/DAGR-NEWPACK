"""
DataFrame schema model and validation for block I/O.

Block inputs/outputs can be scalars, vectors, or schema'd DataFrames.
This module defines the schema representation and validation for DataFrame fields.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ColumnSchema(BaseModel):
    """Schema for a single column in a DataFrame."""

    name: str = Field(description="Column name")
    dtype: str = Field(description="Pandas dtype string, e.g. float64, datetime64[ns], object")
    description: str = Field(default="", description="Human-readable description of the column")
    optional: bool = Field(default=False, description="Whether the column may be missing or all-null")


class DataFrameSchema(BaseModel):
    """Schema for a DataFrame (table-level name, description, and columns)."""

    name: str = Field(description="Logical table/field name")
    description: str = Field(default="", description="Human-readable description of the table")
    columns: List[ColumnSchema] = Field(default_factory=list, description="Column definitions")

    def to_document_text(self, direction: str, block_name: str, field_name: str) -> str:
        """Build rich text for ChromaDB: table description + column names and descriptions."""
        parts = [f"{block_name} {direction} {field_name}: {self.description}"]
        if self.columns:
            col_parts = [
                f"{c.name} ({c.dtype}): {c.description or 'no description'}"
                for c in self.columns
            ]
            parts.append("Columns: " + "; ".join(col_parts))
        return ". ".join(parts)

    def model_dump_serializable(self) -> Dict[str, Any]:
        """Return dict suitable for JSON/ChromaDB (no non-serializable types)."""
        return self.model_dump()


def validate_dataframe(
    df: "Any",
    schema: DataFrameSchema,
) -> List[Dict[str, Any]]:
    """
    Validate a DataFrame (or list of dicts) against a DataFrameSchema.

    Returns a list of errors; empty list means valid.
    Each error is a dict with keys: code, message, column (optional).
    """
    import pandas as pd

    errors: List[Dict[str, Any]] = []
    if df is None or (isinstance(df, list) and len(df) == 0):
        return errors  # empty is valid unless schema requires columns

    if isinstance(df, list) and df and isinstance(df[0], dict):
        _df = pd.DataFrame(df)
    elif isinstance(df, pd.DataFrame):
        _df = df
    else:
        errors.append({"code": "INVALID_TYPE", "message": "Expected DataFrame or list of dicts"})
        return errors

    required_columns = [c.name for c in schema.columns if not c.optional]
    for col_name in required_columns:
        if col_name not in _df.columns:
            errors.append({
                "code": "MISSING_COLUMN",
                "message": f"Missing required column: {col_name}",
                "column": col_name,
            })

    for col_spec in schema.columns:
        if col_spec.name not in _df.columns:
            if col_spec.optional:
                continue
            errors.append({
                "code": "MISSING_COLUMN",
                "message": f"Missing column: {col_spec.name}",
                "column": col_spec.name,
            })
            continue
        actual_dtype = str(_df[col_spec.name].dtype)
        # Allow flexible dtype match (e.g. int64 vs Int64)
        if col_spec.dtype and actual_dtype != col_spec.dtype:
            # Soft check: only warn if clearly incompatible (e.g. object vs float64)
            if not _is_dtype_compatible(actual_dtype, col_spec.dtype):
                errors.append({
                    "code": "DTYPE_MISMATCH",
                    "message": f"Column {col_spec.name}: expected dtype {col_spec.dtype}, got {actual_dtype}",
                    "column": col_spec.name,
                })
    return errors


def _is_dtype_compatible(actual: str, expected: str) -> bool:
    """Return True if actual dtype is compatible with expected (e.g. int64 vs Int64)."""
    a = actual.lower().replace(" ", "")
    e = expected.lower().replace(" ", "")
    if a == e:
        return True
    # Common aliases
    if a in ("int64", "int32", "int") and e in ("int64", "int32", "int"):
        return True
    if a in ("float64", "float32", "float") and e in ("float64", "float32", "float"):
        return True
    if "datetime" in a and "datetime" in e:
        return True
    return False


def validate_dataframe_inputs(
    inputs: Dict[str, Any],
    schemas: Dict[str, DataFrameSchema],
) -> List[Dict[str, Any]]:
    """
    Validate input fields that have a declared DataFrame schema.

    Returns a flat list of all validation errors.
    Blocks can call this at the start of execute() for inputs that are DataFrame fields.
    """
    all_errors: List[Dict[str, Any]] = []
    for field_name, schema in schemas.items():
        value = inputs.get(field_name)
        if value is None:
            continue
        errs = validate_dataframe(value, schema)
        for e in errs:
            all_errors.append({**e, "field": field_name})
    return all_errors
