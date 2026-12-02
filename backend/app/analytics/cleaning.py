"""Data validation and cleaning workflow nodes."""

from pathlib import Path
from typing import Any, Dict

import pandas as pd

from backend.app.analytics.helpers import (
    append_log,
    append_warning,
    coerce_numeric,
    filter_dataframe,
    get_run_dataframe,
    resolve_col,
    set_run_dataframe,
)
from backend.app.services.storage import load_dataframe_from_path


def node_validate(state: Dict[str, Any]) -> Dict[str, Any]:
    """Load uploaded dataset, verify non-empty shape, and record missing/duplicate baseline."""
    run_id = str(state.get("run_id", "local"))
    dataset_path = str(state["dataset_path"])
    file_format = str(state.get("file_format", Path(dataset_path).suffix.lstrip(".") or "csv"))
    df = load_dataframe_from_path(dataset_path, file_format)

    mapping = state.get("column_mapping") or {}
    filters = state.get("filters") or {}
    if filters:
        df = filter_dataframe(df, mapping, filters)

    rows = int(len(df))
    miss = int(df.isna().sum().sum())
    dup = int(df.duplicated().sum())

    cleaned_path = state.get("cleaned_path")
    set_run_dataframe(run_id, df, cleaned_path=cleaned_path)

    results = dict(state.get("results", {}))
    results["validation"] = {
        "raw_rows": rows,
        "raw_columns": int(len(df.columns)),
        "raw_missing_cells": miss,
        "raw_duplicates": dup,
    }
    return {
        "results": results,
        "log": append_log(state, f"validate: {rows} rows, {miss} missing cells, {dup} duplicate rows"),
    }


def node_clean(state: Dict[str, Any]) -> Dict[str, Any]:
    """Deduplicate rows, parse dates, fill categorical unknowns, and impute numeric missing values."""
    run_id = str(state.get("run_id", "local"))
    mapping = state.get("column_mapping") or {}
    df = get_run_dataframe(state).drop_duplicates().copy()

    date_col = resolve_col(df, "date", mapping)
    rev_col = resolve_col(df, "revenue", mapping)
    cost_col = resolve_col(df, "cost", mapping)
    qty_col = resolve_col(df, "quantity", mapping)
    prod_col = resolve_col(df, "product", mapping)
    reg_col = resolve_col(df, "region", mapping) or resolve_col(df, "department", mapping)

    warnings = list(state.get("warnings", []))
    dropped_bad_dates = 0

    if date_col and date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
        bad_mask = df[date_col].isna()
        dropped_bad_dates = int(bad_mask.sum())
        if dropped_bad_dates > 0:
            df = df[~bad_mask].copy()
            warnings = append_warning(
                {"warnings": warnings},
                f"Dropped {dropped_bad_dates} row(s) with unparseable dates in '{date_col}'.",
            )

    for cat_col in [c for c in (prod_col, reg_col) if c and c in df.columns]:
        df[cat_col] = df[cat_col].fillna("Unknown").astype(str)

    # Coerce numeric measure columns and impute via group median then global median
    group_key = None
    if prod_col and prod_col in df.columns:
        group_key = df[prod_col]
    elif date_col and date_col in df.columns and not df.empty:
        group_key = df[date_col].dt.month

    for num_col in [c for c in (rev_col, cost_col, qty_col) if c and c in df.columns]:
        df[num_col] = coerce_numeric(df[num_col])
        if df[num_col].isna().any() and df[num_col].notna().any():
            if group_key is not None:
                df[num_col] = df[num_col].fillna(df.groupby(group_key)[num_col].transform("median"))
            overall_med = df[num_col].median()
            if not pd.isna(overall_med):
                df[num_col] = df[num_col].fillna(float(overall_med))

    # Fill any remaining non-mapped categorical/object missing cells safely
    for col in df.columns:
        if col in (rev_col, cost_col, qty_col):
            continue
        if df[col].isna().any():
            if pd.api.types.is_numeric_dtype(df[col]) and df[col].notna().any():
                med = df[col].median()
                if not pd.isna(med):
                    df[col] = df[col].fillna(float(med))
            elif not pd.api.types.is_datetime64_any_dtype(df[col]) and not pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna("Unknown")

    clean_rows = int(len(df))
    remaining_missing = int(df.isna().sum().sum())

    cleaned_path = state.get("cleaned_path")
    set_run_dataframe(run_id, df, cleaned_path=cleaned_path)

    results = dict(state.get("results", {}))
    results["cleaning"] = {
        "clean_rows": clean_rows,
        "dropped_bad_dates": dropped_bad_dates,
        "remaining_missing_cells": remaining_missing,
        "resolved_columns": {
            k: v
            for k, v in {
                "date": date_col,
                "revenue": rev_col,
                "cost": cost_col,
                "quantity": qty_col,
                "product": prod_col,
                "region": reg_col,
            }.items()
            if v is not None
        },
    }

    return {
        "results": results,
        "warnings": warnings,
        "log": append_log(
            state,
            f"clean: deduplicated & imputed -> {clean_rows} rows, {remaining_missing} missing",
        ),
    }
