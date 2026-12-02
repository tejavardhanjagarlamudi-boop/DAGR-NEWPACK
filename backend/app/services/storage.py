"""File upload validation, safe disk storage, and multi-format resilient tabular parsing."""

import csv
from html.parser import HTMLParser
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Literal, Optional, Tuple
import uuid
import warnings
import xml.etree.ElementTree as ET
import zipfile

from fastapi import HTTPException, status
import pandas as pd

from backend.app.core.config import get_settings

ALLOWED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xlsm", ".xls", ".json", ".jsonl"}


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
            detail=(
                f"Unsupported file type '{ext or 'none'}'. "
                "Supported types: CSV, TSV, TXT, XLSX, XLSM, XLS, JSON, JSONL."
            ),
        )
    return ext


def _clean_empty_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Drop completely blank rows and empty unnamed spreadsheet columns without dropping named columns."""
    cleaned = df.dropna(how="all")
    unnamed_empty_cols = [
        c for c in cleaned.columns if str(c).strip().startswith("Unnamed:") and bool(cleaned[c].isna().all())
    ]
    if unnamed_empty_cols:
        cleaned = cleaned.drop(columns=unnamed_empty_cols)
    return cleaned


def _promote_header_if_unnamed(df: pd.DataFrame) -> pd.DataFrame:
    """Clean empty rows/columns and promote embedded header rows when top rows are banners."""
    df = _clean_empty_frame(df).copy()
    if df.empty or len(df.columns) == 0:
        return df

    unnamed_ratio = sum(1 for c in df.columns if str(c).startswith("Unnamed:")) / max(len(df.columns), 1)
    if unnamed_ratio > 0.4 and len(df) > 1:
        for ridx in range(min(15, len(df))):
            row_vals = df.iloc[ridx]
            non_null = int(row_vals.notna().sum())
            if non_null >= max(2, len(df.columns) // 2):
                candidate = df.iloc[ridx + 1 :].copy()
                candidate.columns = [
                    str(v).strip() if pd.notna(v) and str(v).strip() else f"Column_{i + 1}"
                    for i, v in enumerate(row_vals)
                ]
                candidate = _clean_empty_frame(candidate)
                if not candidate.empty:
                    return candidate
    return df


def _decode_text(content: bytes) -> str:
    """Decode raw tabular text bytes cleanly across UTF-8-SIG, UTF-16, CP1252, and Latin-1."""
    for enc in ("utf-8-sig", "utf-8", "utf-16", "utf-16-le", "utf-16-be", "cp1252", "latin-1"):
        try:
            text = content.decode(enc)
            if "\x00" not in text[:200] or enc.startswith("utf-16"):
                return text
        except UnicodeDecodeError:
            continue
    return content.decode("utf-8", errors="replace")


def _detect_csv_start_and_sep(lines: List[str], default_sep: Optional[str]) -> Tuple[int, str]:
    """Find best delimiter and skip leading metadata banner lines in CSV/TSV files."""
    non_empty = [(idx, ln) for idx, ln in enumerate(lines[:30]) if ln.strip()]
    if not non_empty:
        return 0, default_sep or ","

    if default_sep and default_sep != ",":
        return non_empty[0][0], default_sep

    candidates = [",", ";", "\t", "|"]
    sample_text = "\n".join(ln for _, ln in non_empty[:10])
    try:
        dialect = csv.Sniffer().sniff(sample_text, delimiters=",;\t|")
        sniffed_sep = dialect.delimiter
        if sniffed_sep in candidates:
            candidates = [sniffed_sep] + [c for c in candidates if c != sniffed_sep]
    except Exception:
        pass

    best_sep = ","
    best_score = 0
    for sep in candidates:
        counts = [len(ln.split(sep)) for _, ln in non_empty[:15]]
        multi = [c for c in counts if c >= 2]
        if len(multi) > best_score:
            best_score = len(multi)
            best_sep = sep

    # Skip leading sparse banner/title rows before actual table header
    col_counts = [(idx, len(ln.split(best_sep))) for idx, ln in non_empty]
    max_cols = max((cnt for _, cnt in col_counts), default=1)
    start_row = 0
    for idx, cnt in col_counts:
        if cnt >= max(2, max_cols // 2) or max_cols == 1:
            start_row = idx
            break
    return start_row, best_sep


def _read_delimited(content: bytes, default_sep: Optional[str] = ",") -> pd.DataFrame:
    """Parse CSV/TSV/TXT with automatic encoding, delimiter, and header-row detection."""
    text = _decode_text(content)
    lines = text.splitlines()
    start_row, sep = _detect_csv_start_and_sep(lines, default_sep)
    sliced_text = "\n".join(lines[start_row:])

    read_attempts: List[Tuple[Optional[str], Literal["c", "python"]]] = [
        (sep, "c"),
        (sep, "python"),
        (None, "python"),
    ]
    for try_sep, try_engine in read_attempts:
        try:
            df = pd.read_csv(
                StringIO(sliced_text),
                sep=try_sep,
                engine=try_engine,
                on_bad_lines="skip",
            )
            df = _promote_header_if_unnamed(df)
            if not df.empty and len(df.columns) > 0:
                return df
        except Exception:
            continue

    raise ValueError("Could not parse delimited text into tabular rows and columns.")


def _col_ref_to_idx(ref: str) -> int:
    """Convert Excel cell ref like 'AB12' into 0-based column index."""
    letters = "".join(ch for ch in ref if ch.isalpha()).upper()
    idx = 0
    for ch in letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _rows_to_dataframe(rows: List[List[Any]]) -> Optional[pd.DataFrame]:
    """Convert raw 2D cell grid into cleaned DataFrame, detecting non-empty header row."""
    non_empty_rows = [r for r in rows if any(v is not None and str(v).strip() != "" for v in r)]
    if len(non_empty_rows) < 1:
        return None
    max_w = max(len(r) for r in non_empty_rows)
    padded = [list(r) + [None] * (max_w - len(r)) for r in non_empty_rows]

    # Pick first dense row (>= half width or >= 2 values) as header
    hdr_idx = 0
    for idx, r in enumerate(padded[:15]):
        filled = sum(1 for v in r if v is not None and str(v).strip() != "")
        if filled >= max(2, max_w // 2) or max_w == 1:
            hdr_idx = idx
            break

    raw_hdr = padded[hdr_idx]
    headers: List[str] = []
    seen: Dict[str, int] = {}
    for i, h in enumerate(raw_hdr):
        base = str(h).strip() if h is not None and str(h).strip() else f"Column_{i + 1}"
        cnt = seen.get(base, 0)
        seen[base] = cnt + 1
        headers.append(base if cnt == 0 else f"{base}_{cnt}")

    data_rows = padded[hdr_idx + 1 :]
    if not data_rows:
        return None
    df = _clean_empty_frame(pd.DataFrame(data_rows, columns=headers))
    return df if not df.empty and len(df.columns) > 0 else None


def _read_ooxml_zip_direct(content: bytes) -> pd.DataFrame:
    """Direct pure-Python XML reader for .xlsx/.xlsm bypassing openpyxl workbook/style quirks."""
    with zipfile.ZipFile(BytesIO(content)) as zf:
        shared_strings: List[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root:
                if si.tag.endswith("si"):
                    texts = [t.text or "" for t in si.iter() if t.tag.endswith("t")]
                    shared_strings.append("".join(texts))

        sheet_files = sorted(
            name for name in zf.namelist() if re.match(r"^xl/worksheets/sheet\d+\.xml$", name)
        )
        for sheet_name in sheet_files:
            root = ET.fromstring(zf.read(sheet_name))
            grid: List[List[Any]] = []
            for row_el in root.iter():
                if not row_el.tag.endswith("}row") and row_el.tag != "row":
                    continue
                row_cells: Dict[int, Any] = {}
                next_idx = 0
                for c_el in row_el:
                    if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                        continue
                    ref = c_el.attrib.get("r")
                    col_idx = _col_ref_to_idx(ref) if ref else next_idx
                    next_idx = col_idx + 1
                    ctype = c_el.attrib.get("t", "")
                    val: Any = None
                    if ctype == "inlineStr":
                        val = "".join(t.text or "" for t in c_el.iter() if t.tag.endswith("t"))
                    else:
                        v_el = next((ch for ch in c_el if ch.tag.endswith("}v") or ch.tag == "v"), None)
                        if v_el is not None and v_el.text is not None:
                            raw_v = v_el.text
                            if ctype == "s":
                                idx_int = int(raw_v)
                                val = shared_strings[idx_int] if idx_int < len(shared_strings) else raw_v
                            elif ctype == "b":
                                val = raw_v == "1"
                            else:
                                try:
                                    f = float(raw_v)
                                    val = int(f) if f.is_integer() else f
                                except ValueError:
                                    val = raw_v
                    row_cells[col_idx] = val
                if row_cells:
                    w = max(row_cells.keys()) + 1
                    grid.append([row_cells.get(i) for i in range(w)])

            df = _rows_to_dataframe(grid)
            if df is not None:
                return df
    raise ValueError("OOXML archive contained no parseable data rows.")


class _HTMLTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._cur_table: List[List[str]] = []
        self._cur_row: List[str] = []
        self._cur_cell: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        if t == "table":
            self._in_table = True
            self._cur_table = []
        elif t == "tr" and self._in_table:
            self._in_row = True
            self._cur_row = []
        elif t in ("td", "th") and self._in_row:
            self._in_cell = True
            self._cur_cell = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("td", "th") and self._in_cell:
            self._in_cell = False
            self._cur_row.append("".join(self._cur_cell).strip())
        elif t == "tr" and self._in_row:
            self._in_row = False
            if self._cur_row:
                self._cur_table.append(self._cur_row)
        elif t == "table" and self._in_table:
            self._in_table = False
            if self._cur_table:
                self.tables.append(self._cur_table)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cur_cell.append(data)


def _read_html_table_fallback(content: bytes) -> pd.DataFrame:
    """Extract tabular data from HTML-disguised .xls exports without lxml/bs4."""
    parser = _HTMLTableParser()
    parser.feed(_decode_text(content))
    for tbl in parser.tables:
        df = _rows_to_dataframe([list(r) for r in tbl])
        if df is not None:
            return df
    raise ValueError("No non-empty HTML tables found.")


def _read_excel_resilient(content: bytes, ext: str) -> pd.DataFrame:
    """Load Excel (.xlsx/.xlsm/.xls) across pandas, openpyxl read_only, raw OOXML zip, xlrd, and HTML/CSV fallbacks."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        # Tier 1: standard pandas ExcelFile (openpyxl for xlsx/xlsm, xlrd for xls)
        engine: Literal["xlrd", "openpyxl"] = "xlrd" if ext == ".xls" else "openpyxl"
        try:
            xl = pd.ExcelFile(BytesIO(content), engine=engine)
            for sheet in xl.sheet_names:
                parsed_df = _promote_header_if_unnamed(xl.parse(sheet))
                if not parsed_df.empty and len(parsed_df.columns) > 0:
                    return parsed_df
        except Exception:
            pass

        # Tier 2: openpyxl read_only=True with reset_dimensions() (ignores invalid <dimension ref="A1"/>)
        if ext in (".xlsx", ".xlsm"):
            try:
                import openpyxl

                wb = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=True)
                try:
                    for ws in wb.worksheets:
                        try:
                            ws.reset_dimensions()
                        except Exception:
                            pass
                        rows = [list(r) for r in ws.iter_rows(values_only=True)]
                        maybe_df = _rows_to_dataframe(rows)
                        if maybe_df is not None:
                            return maybe_df
                finally:
                    wb.close()
            except Exception:
                pass

            # Tier 3: direct pure-Python OOXML Zip XML extractor
            try:
                return _read_ooxml_zip_direct(content)
            except Exception:
                pass

        # Tier 4: HTML-table exported as .xls or disguised text CSV/TSV
        head_lower = content[:500].lstrip().lower()
        if b"<html" in head_lower or b"<table" in head_lower:
            try:
                return _read_html_table_fallback(content)
            except Exception:
                pass

        if not content.startswith(b"PK\x03\x04") and not content.startswith(b"\xd0\xcf\x11\xe0"):
            try:
                return _read_delimited(content, default_sep=",")
            except Exception:
                pass

    raise ValueError(
        "Workbook contains no valid non-empty tabular sheet (checked Excel, read-only dimensions, OOXML, HTML, and text formats)."
    )


def _read_json_resilient(content: bytes) -> pd.DataFrame:
    """Parse JSON arrays, nested arrays, wrapped dict payloads, single records, or JSONL lines."""
    text = _decode_text(content).strip()
    if not text:
        raise ValueError("JSON file is empty.")
    try:
        raw: Any = json.loads(text)
        if isinstance(raw, list):
            if not raw:
                raise ValueError("JSON array is empty.")
            if isinstance(raw[0], dict):
                return pd.json_normalize(raw)
            if isinstance(raw[0], list) and len(raw) >= 2:
                df = _rows_to_dataframe(raw)
                if df is not None:
                    return df
            return pd.DataFrame(raw)
        if isinstance(raw, dict):
            for key in ("data", "records", "rows", "items", "results"):
                val = raw.get(key)
                if isinstance(val, list) and val:
                    return pd.json_normalize(val) if isinstance(val[0], dict) else pd.DataFrame(val)
            # Search any first non-empty list-of-dicts inside object
            for val in raw.values():
                if isinstance(val, list) and val and isinstance(val[0], dict):
                    return pd.json_normalize(val)
            # Check columnar vs single scalar object
            if any(isinstance(v, list) for v in raw.values()):
                return pd.DataFrame(raw)
            return pd.DataFrame([raw])
        raise ValueError("JSON root must be an array or object.")
    except json.JSONDecodeError:
        lines: List[Any] = []
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                lines.append(json.loads(stripped))
        if lines and isinstance(lines[0], dict):
            return pd.json_normalize(lines)
        if lines:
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
            df = _read_delimited(content, default_sep=None)
        elif ext in (".xlsx", ".xlsm", ".xls"):
            df = _read_excel_resilient(content, ext)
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

    df = _clean_empty_frame(df)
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
