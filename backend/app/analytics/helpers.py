"""Column-role resolution, run-scoped DataFrame storage, and JSON-safe numeric helpers."""

import math
from pathlib import Path
import threading
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd


_DF_LOCK = threading.Lock()
_RUN_DATAFRAMES: Dict[str, pd.DataFrame] = {}


def set_run_dataframe(run_id: str, df: pd.DataFrame, cleaned_path: Optional[str] = None) -> None:
    """Store working DataFrame in memory and optionally persist as CSV for checkpoint resume."""
    with _DF_LOCK:
        _RUN_DATAFRAMES[run_id] = df
    if cleaned_path:
        path = Path(cleaned_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False)


def get_run_dataframe(state: Dict[str, Any]) -> pd.DataFrame:
    """Retrieve working DataFrame from run store or checkpointed CSV path."""
    run_id = str(state.get("run_id", ""))
    with _DF_LOCK:
        if run_id and run_id in _RUN_DATAFRAMES:
            return _RUN_DATAFRAMES[run_id]

    cleaned_path = state.get("cleaned_path")
    if cleaned_path and Path(cleaned_path).exists():
        df = pd.read_csv(cleaned_path)
        date_col = resolve_col(df, "date", state.get("column_mapping"))
        if date_col and date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        if run_id:
            with _DF_LOCK:
                _RUN_DATAFRAMES[run_id] = df
        return df

    raise RuntimeError("Working DataFrame is not available in state or checkpoint store.")


def clear_run_dataframe(run_id: str) -> None:
    """Release in-memory DataFrame reference once a run finishes."""
    with _DF_LOCK:
        _RUN_DATAFRAMES.pop(run_id, None)


def resolve_col(
    df: pd.DataFrame,
    role: str,
    column_mapping: Optional[Dict[str, str]] = None,
) -> Optional[str]:
    """
    Resolve a semantic role (`date`, `revenue`, `cost`, `product`, `region`, `customer_id`, etc.)
    to an actual DataFrame column name using user/scanner mapping first, then case-insensitive hints.
    """
    mapping = column_mapping or {}
    mapped = mapping.get(role)
    if mapped and mapped in df.columns:
        return mapped

    hints: Dict[str, tuple[str, ...]] = {
        "date": ("order_date", "signup_date", "transaction_date", "date", "month", "period"),
        "revenue": ("revenue", "sales", "total_spend", "spend", "amount", "turnover", "income", "gmv"),
        "cost": ("cost", "expense", "expenses", "cogs", "opex"),
        "profit": ("profit", "net_income", "ebitda", "margin_amount"),
        "quantity": ("quantity", "qty", "units", "orders"),
        "product": ("product", "item", "sku", "category", "service", "plan"),
        "region": ("region", "country", "state", "city", "territory", "market", "department", "segment", "channel"),
        "department": ("department", "dept", "segment", "channel", "division"),
        "customer_id": ("customer_id", "client_id", "user_id", "account_id", "cust_id", "customer"),
        "order_id": ("order_id", "invoice_id", "transaction_id", "txn_id"),
    }
    cols_lower = {str(c).lower(): str(c) for c in df.columns}
    for candidate in hints.get(role, (role,)):
        if candidate in cols_lower:
            return cols_lower[candidate]
    for candidate in hints.get(role, (role,)):
        for lc, orig in cols_lower.items():
            if candidate in lc:
                return orig
    return None


def coerce_numeric(series: pd.Series) -> pd.Series:
    """Coerce numeric strings (including currency symbols and commas) into float64."""
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    cleaned = series.astype(str).str.strip()
    cleaned = cleaned.str.replace(r"^(Rs\.?|INR|USD|EUR|£|\$|€)\s*", "", regex=True)
    cleaned = cleaned.str.replace(",", "", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert numeric scalar safely to JSON-compliant finite float."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return default
    if math.isnan(f) or math.isinf(f):
        return default
    return f


def append_log(state: Dict[str, Any], message: str) -> list[str]:
    """Append log line cleanly without mutating prior state list."""
    return list(state.get("log", [])) + [message]


def append_warning(state: Dict[str, Any], message: str) -> list[str]:
    """Append warning line cleanly if not already present."""
    existing = list(state.get("warnings", []))
    if message not in existing:
        existing.append(message)
    return existing


def filter_dataframe(df: pd.DataFrame, column_mapping: Optional[Dict[str, str]], filters: Optional[Dict[str, Any]]) -> pd.DataFrame:
    """Apply optional date range, product/category, and region/department filters to a DataFrame."""
    if not filters:
        return df
    out = df.copy()
    date_col = resolve_col(out, "date", column_mapping)
    if date_col and date_col in out.columns:
        out[date_col] = pd.to_datetime(out[date_col], errors="coerce")
        start_date = filters.get("start_date")
        end_date = filters.get("end_date")
        if start_date:
            out = out[out[date_col] >= pd.to_datetime(start_date)]
        if end_date:
            out = out[out[date_col] <= pd.to_datetime(end_date)]

    product_col = resolve_col(out, "product", column_mapping)
    product_val = filters.get("product")
    if product_col and product_col in out.columns and product_val:
        out = out[out[product_col].astype(str) == str(product_val)]

    region_col = resolve_col(out, "region", column_mapping) or resolve_col(out, "department", column_mapping)
    region_val = filters.get("region")
    if region_col and region_col in out.columns and region_val:
        out = out[out[region_col].astype(str) == str(region_val)]

    return out
