"""Pytest configuration and isolated temp storage fixtures."""

import os
from pathlib import Path
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


@pytest.fixture()
def sample_paths() -> dict[str, Path]:
    """Return paths to generated synthetic sample datasets."""
    base = ROOT_DIR / "data" / "samples"
    return {
        "sales": base / "Company_Sales.csv",
        "finance": base / "Company_Finance.csv",
        "customers": base / "Company_Customers.csv",
    }


@pytest.fixture()
def isolated_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Isolate database, checkpoints, uploads, charts, and reports inside pytest tmp_path."""
    db_file = tmp_path / "test_analytics.db"
    cp_file = tmp_path / "test_checkpoints.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("LANGGRAPH_CHECKPOINT_DB", str(cp_file))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))
    monkeypatch.setenv("CHARTS_DIR", str(tmp_path / "charts"))
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("LLM_PROVIDER", "rule_based")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-for-pytest-suite-32bytes")

    from backend.app.core.config import get_settings
    from backend.app.db.session import init_db, reset_engine

    get_settings.cache_clear()
    settings = get_settings()
    reset_engine(settings.DATABASE_URL)
    init_db()
    yield tmp_path
    get_settings.cache_clear()
