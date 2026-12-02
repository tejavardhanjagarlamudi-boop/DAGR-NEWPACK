"""File upload validation, safe disk storage, and tabular dataset loading."""

from io import BytesIO
import json
from pathlib import Path
import re
from typing import Tuple
import uuid

import pandas as pd
from fastapi import HTTPException, status

from backend.app.core.config import get_settings

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".json"}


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
            detail=f"Unsupported file type '{ext or 'none'}'. Allowed types: CSV, XLSX, JSON.",
        )
    return ext


def load_dataframe_from_bytes(content: bytes, ext: str) -> pd.DataFrame:
    """Parse raw file bytes into a pandas DataFrame and validate non-empty structure."""
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    try:
        if ext == ".csv":
            try:
                df = pd.read_csv(BytesIO(content), encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(BytesIO(content), encoding="latin-1")
        elif ext == ".xlsx":
            df = pd.read_excel(BytesIO(content), engine="openpyxl")
        elif ext == ".json":
            raw = json.loads(content.decode("utf-8"))
            if isinstance(raw, list):
                df = pd.DataFrame(raw)
            elif isinstance(raw, dict):
                if "data" in raw and isinstance(raw["data"], list):
                    df = pd.DataFrame(raw["data"])
                elif "records" in raw and isinstance(raw["records"], list):
                    df = pd.DataFrame(raw["records"])
                else:
                    df = pd.DataFrame(raw)
            else:
                raise ValueError("JSON root must be an array of records or a columnar object.")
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
