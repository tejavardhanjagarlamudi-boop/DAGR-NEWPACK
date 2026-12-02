"""Dataset profiling, column-kind classification, role detection, and quality scoring."""

import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

SUPPORTED_ROLES = [
    "date",
    "revenue",
    "cost",
    "profit",
    "quantity",
    "price",
    "product",
    "region",
    "department",
    "customer_id",
    "order_id",
]

ROLE_PATTERNS: List[Tuple[str, Tuple[str, ...]]] = [
    ("date", ("order_date", "signup_date", "transaction_date", "date", "month", "period", "timestamp")),
    ("customer_id", ("customer_id", "client_id", "user_id", "account_id", "cust_id", "buyer_id", "customer")),
    ("order_id", ("order_id", "invoice_id", "transaction_id", "txn_id", "receipt_id")),
    ("revenue", ("revenue", "sales", "total_spend", "spend", "amount", "turnover", "income", "gmv", "mrr", "arr", "ltv")),
    ("cost", ("cost", "expense", "expenses", "cogs", "opex", "spend_cost")),
    ("profit", ("profit", "net_income", "ebitda", "gross_margin", "margin_amount")),
    ("quantity", ("quantity", "qty", "units", "order_count", "orders", "volume")),
    ("price", ("unit_price", "price", "rate", "arpu")),
    ("product", ("product", "item", "sku", "category", "service", "plan", "tier")),
    ("region", ("region", "country", "state", "city", "territory", "market", "location", "zone")),
    ("department", ("department", "dept", "segment", "channel", "division", "team", "cohort")),
]

DATE_STRING_RE = re.compile(r"^\d{4}[-/]\d{1,2}([-/]\d{1,2})?|^\d{1,2}[-/]\d{1,2}[-/]\d{2,4}")


def _clean_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    if math.isnan(f) or math.isinf(f):
        return None
    return round(f, 4)


def _try_parse_datetime_series(series: pd.Series, col_name: str) -> Optional[pd.Series]:
    """Attempt datetime parsing only when column name or values look like dates."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return series
    if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return None
    non_null = series.dropna().astype(str).str.strip()
    if non_null.empty:
        return None
    sample = non_null.head(50)
    name_looks_date = any(tok in col_name.lower() for tok in ("date", "month", "period", "time"))
    values_look_date = float(sample.str.match(DATE_STRING_RE).mean()) >= 0.6
    if not name_looks_date and not values_look_date:
        return None
    parsed = pd.to_datetime(series, errors="coerce", format="mixed")
    valid_ratio = float(parsed.notna().sum()) / max(int(series.notna().sum()), 1)
    return parsed if valid_ratio >= 0.75 else None


def _coerce_numeric_preview(series: pd.Series) -> Optional[pd.Series]:
    """Detect numeric series even if formatted with currency/commas."""
    if pd.api.types.is_bool_dtype(series):
        return None
    if pd.api.types.is_numeric_dtype(series):
        return pd.to_numeric(series, errors="coerce")
    non_null = series.dropna().astype(str).str.strip()
    if non_null.empty:
        return None
    cleaned = non_null.str.replace(r"^(Rs\.?|INR|USD|EUR|£|\$|€)\s*", "", regex=True)
    cleaned = cleaned.str.replace(",", "", regex=False)
    numeric = pd.to_numeric(cleaned, errors="coerce")
    ratio = float(numeric.notna().sum()) / max(len(non_null), 1)
    return numeric if ratio >= 0.85 else None


def _classify_column(
    col_name: str, series: pd.Series
) -> Tuple[str, Dict[str, Any], Optional[pd.Series], Optional[pd.Series]]:
    """Classify a DataFrame column kind and collect safe aggregate stats."""
    lower = col_name.lower().strip()
    missing = int(series.isna().sum())
    total = int(len(series))
    unique = int(series.nunique(dropna=True))

    parsed_dt = _try_parse_datetime_series(series, col_name)
    if parsed_dt is not None:
        valid_dt = parsed_dt.dropna()
        stats = {
            "kind": "datetime",
            "dtype": str(series.dtype),
            "missing": missing,
            "missing_pct": round(missing / max(total, 1) * 100.0, 2),
            "unique": unique,
            "min_date": valid_dt.min().strftime("%Y-%m-%d") if not valid_dt.empty else None,
            "max_date": valid_dt.max().strftime("%Y-%m-%d") if not valid_dt.empty else None,
        }
        return "datetime", stats, parsed_dt, None

    if pd.api.types.is_bool_dtype(series):
        stats = {
            "kind": "boolean",
            "dtype": str(series.dtype),
            "missing": missing,
            "missing_pct": round(missing / max(total, 1) * 100.0, 2),
            "unique": unique,
        }
        return "boolean", stats, None, None

    numeric = _coerce_numeric_preview(series)
    if numeric is not None and not (
        "id" in lower and (lower.endswith("_id") or lower == "id" or lower.endswith("id"))
    ):
        valid_num = numeric.dropna()
        stats = {
            "kind": "numeric",
            "dtype": str(series.dtype),
            "missing": missing,
            "missing_pct": round(missing / max(total, 1) * 100.0, 2),
            "unique": unique,
            "min": _clean_float(valid_num.min()) if not valid_num.empty else None,
            "max": _clean_float(valid_num.max()) if not valid_num.empty else None,
            "mean": _clean_float(valid_num.mean()) if not valid_num.empty else None,
            "median": _clean_float(valid_num.median()) if not valid_num.empty else None,
            "std": _clean_float(valid_num.std()) if len(valid_num) > 1 else 0.0,
        }
        return "numeric", stats, None, numeric

    is_id_name = lower == "id" or lower.endswith("_id") or "customer_id" in lower or "order_id" in lower
    high_cardinality = total > 20 and unique / max(total - missing, 1) > 0.7
    if is_id_name or (high_cardinality and numeric is None):
        kind = "identifier"
    else:
        kind = "categorical"

    top_values: List[Dict[str, Any]] = []
    if kind == "categorical":
        vc = series.dropna().astype(str).value_counts().head(5)
        top_values = [{"value": str(idx), "count": int(cnt)} for idx, cnt in vc.items()]

    stats = {
        "kind": kind,
        "dtype": str(series.dtype),
        "missing": missing,
        "missing_pct": round(missing / max(total, 1) * 100.0, 2),
        "unique": unique,
        "top_values": top_values,
    }
    return kind, stats, None, None


def _suggest_column_mapping(
    columns_info: Dict[str, Dict[str, Any]],
) -> Tuple[Dict[str, str], List[Dict[str, Any]]]:
    """Detect semantic business roles from column kinds and names without hard-coding fixed schemas."""
    mapping: Dict[str, str] = {}
    used_cols: set[str] = set()
    warnings: List[Dict[str, Any]] = []

    # 1. Exact/substring role matching filtered by compatible column kind
    role_allowed_kinds = {
        "date": {"datetime"},
        "revenue": {"numeric"},
        "cost": {"numeric"},
        "profit": {"numeric"},
        "quantity": {"numeric"},
        "price": {"numeric"},
        "product": {"categorical"},
        "region": {"categorical"},
        "department": {"categorical"},
        "customer_id": {"identifier", "categorical", "numeric"},
        "order_id": {"identifier", "categorical", "numeric"},
    }

    for role, patterns in ROLE_PATTERNS:
        allowed_kinds = role_allowed_kinds[role]
        best_col: Optional[str] = None
        best_score = -1
        for col_name, info in columns_info.items():
            if col_name in used_cols:
                continue
            if info["kind"] not in allowed_kinds:
                continue
            lower = col_name.lower().strip()
            for idx, pat in enumerate(patterns):
                if lower == pat:
                    score = 100 - idx
                    if score > best_score:
                        best_score = score
                        best_col = col_name
                elif pat in lower:
                    score = 50 - idx
                    if score > best_score:
                        best_score = score
                        best_col = col_name
        if best_col is not None:
            mapping[role] = best_col
            used_cols.add(best_col)

    # 2. Generic fallbacks when datasets use unfamiliar column names
    if "date" not in mapping:
        dt_cols = [c for c, info in columns_info.items() if info["kind"] == "datetime" and c not in used_cols]
        if dt_cols:
            mapping["date"] = dt_cols[0]
            used_cols.add(dt_cols[0])
        else:
            warnings.append({
                "severity": "P1",
                "code": "NO_DATE_COLUMN",
                "message": "No datetime column detected automatically; time-series and forecasting require mapping a date column.",
            })

    if "revenue" not in mapping:
        num_cols = [
            c for c, info in columns_info.items()
            if info["kind"] == "numeric" and c not in used_cols
        ]
        if num_cols:
            # Prefer non-quantity numeric column with largest mean magnitude as primary measure
            num_cols_sorted = sorted(
                num_cols,
                key=lambda c: abs(columns_info[c].get("mean") or 0.0),
                reverse=True,
            )
            chosen = num_cols_sorted[0]
            mapping["revenue"] = chosen
            used_cols.add(chosen)
            warnings.append({
                "severity": "P1",
                "code": "UNCERTAIN_PRIMARY_MEASURE",
                "message": f"No explicit revenue/sales column name found; mapped '{chosen}' as primary numeric measure. Adjust in column mapping if needed.",
            })
        else:
            warnings.append({
                "severity": "P0",
                "code": "NO_NUMERIC_MEASURE",
                "message": "No numeric measure column found; predictive and financial analytics cannot run until a numeric column is present.",
            })

    # If a dataset has 'department' or 'segment' without 'product'/'region', keep mapping clear
    if "product" not in mapping and "region" not in mapping:
        cat_cols = [c for c, info in columns_info.items() if info["kind"] == "categorical" and c not in used_cols]
        if cat_cols:
            mapping["product"] = cat_cols[0]
            used_cols.add(cat_cols[0])
            if len(cat_cols) > 1:
                mapping["region"] = cat_cols[1]
                used_cols.add(cat_cols[1])

    # Assign detected role onto column info
    reverse_map = {col: role for role, col in mapping.items()}
    for col_name, info in columns_info.items():
        if col_name in reverse_map:
            info["role"] = reverse_map[col_name]
        elif info["kind"] == "numeric":
            info["role"] = "numeric_measure"
        elif info["kind"] == "categorical":
            info["role"] = "categorical_dimension"
        elif info["kind"] == "datetime":
            info["role"] = "datetime"
        else:
            info["role"] = info["kind"]

    return mapping, warnings


def scan_dataframe(
    df: pd.DataFrame,
    filename: str,
    existing_mapping: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, Any], Dict[str, str], float, List[Dict[str, Any]]]:
    """
    Scan an uploaded DataFrame and return `(profile, column_mapping, quality_score, warnings)`.

    Raw row records are never placed into planner-facing profile summaries.
    """
    rows = int(len(df))
    cols = int(len(df.columns))
    duplicates = int(df.duplicated().sum())
    total_cells = max(rows * cols, 1)
    missing_cells = int(df.isna().sum().sum())

    columns_info: Dict[str, Dict[str, Any]] = {}
    parsed_dates: Dict[str, pd.Series] = {}

    for col in df.columns:
        kind, stats, parsed_dt, _ = _classify_column(str(col), df[col])
        columns_info[str(col)] = stats
        if kind == "datetime" and parsed_dt is not None:
            parsed_dates[str(col)] = parsed_dt

    suggested_mapping, warnings = _suggest_column_mapping(columns_info)

    # Apply explicit user mapping when supplied (honoring unassignments and overrides cleanly)
    if existing_mapping is not None:
        final_mapping = {
            role: col_name
            for role, col_name in existing_mapping.items()
            if col_name in columns_info and role in SUPPORTED_ROLES
        }
        reverse = {col: role for role, col in final_mapping.items()}
        for col_name, info in columns_info.items():
            if col_name in reverse:
                info["role"] = reverse[col_name]
            elif info["kind"] == "numeric":
                info["role"] = "numeric_measure"
            elif info["kind"] == "categorical":
                info["role"] = "categorical_dimension"
            elif info["kind"] == "datetime":
                info["role"] = "datetime"
            else:
                info["role"] = info["kind"]
    else:
        final_mapping = dict(suggested_mapping)

    # Date range summary
    date_range: Dict[str, Any] = {"start": None, "end": None, "months_covered": 0}
    date_col = final_mapping.get("date")
    if date_col and date_col in parsed_dates:
        dt_series = parsed_dates[date_col].dropna()
        if not dt_series.empty:
            start_dt = dt_series.min()
            end_dt = dt_series.max()
            months = max(1, (end_dt.year - start_dt.year) * 12 + (end_dt.month - start_dt.month) + 1)
            date_range = {
                "start": start_dt.strftime("%Y-%m-%d"),
                "end": end_dt.strftime("%Y-%m-%d"),
                "months_covered": int(months),
            }

    if duplicates > 0:
        warnings.append({
            "severity": "P2",
            "code": "DUPLICATE_ROWS",
            "message": f"Detected {duplicates} duplicate row(s) that will be removed by the clean node.",
        })
    if missing_cells > 0:
        warnings.append({
            "severity": "P2",
            "code": "MISSING_VALUES",
            "message": f"Detected {missing_cells} missing cell(s) across the dataset.",
        })

    completeness = max(0.0, 1.0 - (missing_cells / total_cells))
    uniqueness = max(0.0, 1.0 - (duplicates / max(rows, 1)))
    date_bonus = 1.0 if date_col else 0.7
    measure_bonus = 1.0 if final_mapping.get("revenue") else 0.5
    quality_score = round((0.45 * completeness + 0.25 * uniqueness + 0.15 * date_bonus + 0.15 * measure_bonus) * 100.0, 1)

    profile: Dict[str, Any] = {
        "file": filename,
        "rows": rows,
        "column_count": cols,
        "duplicates": duplicates,
        "missing_cells": missing_cells,
        "quality_score": quality_score,
        "date_range": date_range,
        "columns": columns_info,
        "suggested_mapping": final_mapping,
    }
    return profile, final_mapping, quality_score, warnings


def extract_planner_metadata(
    profile: Dict[str, Any],
    column_mapping: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Build a strictly metadata-only summary safe to send to external LLMs.

    Never includes raw data rows or sample string values.
    """
    cols_meta: Dict[str, Dict[str, Any]] = {}
    for col_name, info in profile.get("columns", {}).items():
        cols_meta[col_name] = {
            "kind": info.get("kind"),
            "role": info.get("role"),
            "missing": info.get("missing", 0),
            "unique": info.get("unique", 0),
        }
    return {
        "file": profile.get("file"),
        "rows": profile.get("rows", 0),
        "duplicates": profile.get("duplicates", 0),
        "missing_cells": profile.get("missing_cells", 0),
        "date_range": profile.get("date_range", {}),
        "column_mapping": column_mapping or profile.get("suggested_mapping", {}),
        "columns": cols_meta,
    }
