"""File upload validation, safe disk storage, and resilient tabular dataset loading."""

from io import BytesIO
import json
from pathlib import Path
import re
from typing import Any, List, Tuple
import uuid
import warnings

from fastapi import HTTPException, status
import pandas as pd

from backend.app.core.config import get_settings

ALLOWED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".json", ".jsonl"}


def sanitize_filename(filename: str) -> str:
    """Strip directory traversal components and unsafe characters from a filename."""
    base = Path(filename or "dataset.csv").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or "dataset.csv"


def detect_extension(filename: str) -> str:
    """Return lowercased file extension and reject unsupported types."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'none'}'. Supported types: CSV, TSV, XLSX, XLSM, JSON, JSONL.",
        )
    return ext


def _read_delimited(content: bytes, default_sep: str | None = ",") -> pd.DataFrame:
    """Try common encodings (UTF-8-SIG, UTF-16, Latin-1) and auto-detect delimiters."""
    last_exc: Exception | None = None
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            df = pd.read_csv(BytesIO(content), encoding=enc, sep=default_sep)
            if len(df.columns) == 1 and default_sep == ",":
                # Retry auto-sniffing semicolon or tab delimiters commonly exported by Excel
                try:
                    sniffed = pd.read_csv(BytesIO(content), encoding=enc, sep=None, engine="python")
                    if len(sniffed.columns) > 1:
                        df = sniffed
                except Exception:
                    pass
            return df
        except UnicodeDecodeError as exc:
            last_exc = exc
        except Exception as exc:
            last_exc = exc
            if default_sep == ",":
                try:
                    return pd.read_csv(BytesIO(content), encoding=enc, sep=None, engine="python")
                except Exception as exc2:
                    last_exc = exc2
    raise ValueError(f"Could not decode delimited text: {last_exc}")


def _read_excel_resilient(content: bytes) -> pd.DataFrame:
    """Load the first non-empty worksheet from an XLSX/XLSM workbook safely."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        xl = pd.ExcelFile(BytesIO(content), engine="openpyxl")
        for sheet in xl.sheet_names:
            df = xl.parse(sheet)
            df = df.dropna(how="all").dropna(axis=1, how="all")
            if df.empty or len(df.columns) == 0:
                continue
            unnamed_ratio = sum(1 for c in df.columns if str(c).startswith("Unnamed:")) / max(len(df.columns), 1)
            if unnamed_ratio > 0.5 and len(df) > 1:
                # Promote first sufficiently populated row when sheets include a top banner
                for ridx in range(min(5, len(df))):
                    row_vals = df.iloc[ridx]
                    if int(row_vals.notna().sum()) >= max(2, len(df.columns) // 2):
                        candidate = df.iloc[ridx + 1 :].copy()
                        candidate.columns = [
                            str(v).strip() if pd.notna(v) and str(v).strip() else f"Column_{i + 1}"
                            for i, v in enumerate(row_vals)
                        ]
                        candidate = candidate.dropna(how="all")
                        if not candidate.empty:
                            return candidate
            return df
    raise ValueError("Workbook contains no non-empty worksheets with tabular rows.")


def _read_json_resilient(content: bytes) -> pd.DataFrame:
    """Parse standard JSON arrays, wrapped records objects, columnar JSON, or JSONL lines."""
    text = content.decode("utf-8-sig")
    try:
        raw: Any = json.loads(text)
        if isinstance(raw, list):
            return pd.DataFrame(raw)
        if isinstance(raw, dict):
            if "data" in raw and isinstance(raw["data"], list):
                return pd.DataFrame(raw["data"])
            if "records" in raw and isinstance(raw["records"], list):
                return pd.DataFrame(raw["records"])
            return pd.DataFrame(raw)
        raise ValueError("JSON root must be an array of records or an object.")
    except json.JSONDecodeError:
        lines: List[Any] = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                lines.append(json.loads(stripped))
        if lines and isinstance(lines[0], dict):
            return pd.DataFrame(lines)
        raise ValueError("Invalid JSON/JSONL tabular payload.")


def load_dataframe_from_bytes(content: bytes, ext: str) -> pd.DataFrame:
    """Parse raw file bytes into a pandas DataFrame and validate non-empty structure."""
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    try:
        if ext == ".csv":
            df = _read_delimited(content, default_sep=",")
        elif ext in (".tsv", ".txt"):
            df = _read_delimited(content, default_sep="\t")
        elif ext in (".xlsx", ".xlsm"):
            df = _read_excel_resilient(content)
        elif ext in (".json", ".jsonl"):
            df = _read_json_resilient(content)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file extension '{ext}'.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse {ext.lstrip('.').upper()} file: {exc}",
        ) from exc

    df = df.dropna(how="all")
    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded dataset contains zero rows or zero columns.",
        )

    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_dataframe_from_path(file_path: str | Path, file_format: str) -> pd.DataFrame:
    """Load a persisted dataset file from disk safely."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Dataset file not found on disk: {path}")
    ext = f".{file_format.lower().lstrip('.')}"
    return load_dataframe_from_bytes(path.read_bytes(), ext)


def validate_and_store_upload(
    filename: str,
    content: bytes,
    dataset_id: str | None = None,
) -> Tuple[str, str, str, pd.DataFrame]:
    """
    Validate file extension, size limit, and parseability, then store on disk.

    Returns `(safe_filename, file_format, storage_path, DataFrame)`.
    """
    settings = get_settings()
    safe_name = sanitize_filename(filename)
    ext = detect_extension(safe_name)

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    df = load_dataframe_from_bytes(content, ext)

    upload_dir = Path(settings.UPLOAD_DIR).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    target_id = dataset_id or str(uuid.uuid4())
    target_path = (upload_dir / f"{target_id}{ext}").resolve()
    if upload_dir not in target_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid upload storage path.",
        )

    target_path.write_bytes(content)
    return safe_name, ext.lstrip("."), str(target_path), df
