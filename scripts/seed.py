"""Idempotent database seed script creating demo users, synthetic datasets, and initial completed runs."""

from datetime import datetime, timezone
from pathlib import Path
import sys
import uuid

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.ai.planner import plan_workflow
from backend.app.core.config import get_settings
from backend.app.core.security import hash_password
from backend.app.db.session import get_session_factory, init_db
from backend.app.models.dataset import Dataset, DatasetProfile
from backend.app.models.run import NodeEvent, RunResult, WorkflowRun
from backend.app.models.user import User
from backend.app.services.scanner import scan_dataframe
from backend.app.services.storage import validate_and_store_upload
from backend.app.workflows.engine import execute_workflow
from scripts.generate_sample_data import generate_all

DEMO_USERS = [
    ("admin@aetheris.ai", "Aarav Mehta (Admin)", "DemoAdmin123!", "admin"),
    ("analyst@aetheris.ai", "Priya Nair (Analyst)", "DemoAnalyst123!", "analyst"),
    ("viewer@aetheris.ai", "Rohan Kapoor (Viewer)", "DemoViewer123!", "viewer"),
]

SAMPLE_SPECS = [
    ("Company_Sales.csv", "Company Retail Sales (2023-2025)", "Multi-region retail product sales synthetic sample"),
    ("Company_Finance.csv", "Company P&L & Cashflow Ledger", "Monthly revenue, operating cost, and anomaly spike synthetic sample"),
    ("Company_Customers.csv", "Company Customer Orders & Cohorts", "Customer order history with RFM & retention columns"),
]


def seed_database() -> None:
    """Populate database with demo accounts, synthetic sample datasets, and initial completed workflow runs."""
    settings = get_settings()
    settings.ensure_directories()
    init_db()

    sample_dir = ROOT_DIR / "data" / "samples"
    if not (sample_dir / "Company_Sales.csv").exists():
        generate_all(sample_dir)

    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        user_map: dict[str, User] = {}
        for email, full_name, password, role in DEMO_USERS:
            user = db.query(User).filter(User.email == email).first()
            if not user:
                user = User(
                    email=email,
                    full_name=full_name,
                    hashed_password=hash_password(password),
                    role=role,
                    org_id="default-org",
                    is_active=True,
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            user_map[email] = user

        owner = user_map["admin@aetheris.ai"]

        for filename, ds_name, desc in SAMPLE_SPECS:
            existing_ds = (
                db.query(Dataset)
                .filter(Dataset.original_filename == filename, Dataset.org_id == "default-org")
                .first()
            )
            if existing_ds:
                continue

            content = (sample_dir / filename).read_bytes()
            dataset_id = str(uuid.uuid4())
            safe_name, fmt, storage_path, df = validate_and_store_upload(
                filename, content, dataset_id=dataset_id
            )
            profile, mapping, quality_score, warnings = scan_dataframe(df, safe_name)

            ds = Dataset(
                id=dataset_id,
                owner_id=owner.id,
                org_id="default-org",
                name=ds_name,
                description=desc,
                original_filename=safe_name,
                file_format=fmt,
                file_size_bytes=len(content),
                storage_path=storage_path,
                row_count=int(len(df)),
                column_count=int(len(df.columns)),
                quality_score=quality_score,
                is_synthetic=True,
                status="ready",
            )
            prof = DatasetProfile(
                dataset_id=dataset_id,
                profile_json=profile,
                column_mapping_json=mapping,
                quality_score=quality_score,
                warnings_json=warnings,
            )
            db.add(ds)
            db.add(prof)
            db.commit()

            plan = plan_workflow(profile, column_mapping=mapping, provider_override="rule_based")
            run = WorkflowRun(
                dataset_id=dataset_id,
                owner_id=owner.id,
                org_id="default-org",
                status="running",
                horizon_months=6,
                planner_used=plan.planner_used,
                spec_json=plan.spec,
                started_at=datetime.now(timezone.utc),
            )
            db.add(run)
            db.commit()
            db.refresh(run)

            events_buffer: list[NodeEvent] = []

            def on_event(node_name, status_val, duration_ms, message, payload):
                events_buffer.append(
                    NodeEvent(
                        run_id=run.id,
                        node_name=node_name,
                        status=status_val,
                        duration_ms=duration_ms,
                        message=message,
                        payload_json=payload,
                    )
                )

            outcome = execute_workflow(
                plan.spec,
                run_id=run.id,
                dataset_path=storage_path,
                file_format=fmt,
                column_mapping=mapping,
                horizon=6,
                thread_id=run.thread_id,
                on_event=on_event,
            )
            for ev in events_buffer:
                db.add(ev)
            db.add(
                RunResult(
                    run_id=run.id,
                    results_json=outcome.get("results", {}),
                    charts_config_json=outcome.get("charts_config", []),
                )
            )
            run.status = "completed"
            run.completed_at = datetime.now(timezone.utc)
            db.commit()

        print("Seed completed: demo users, 3 sample datasets, and completed runs ready.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
