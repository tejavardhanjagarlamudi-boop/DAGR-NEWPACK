"""Background worker pool executing LangGraph runs with DB event persistence and cancellation."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import threading
from typing import Any, Dict, Optional

from backend.app.db.session import get_session_factory
from backend.app.models.dataset import Dataset, DatasetProfile
from backend.app.models.run import NodeEvent, RunResult, WorkflowRun
from backend.app.workflows.engine import RunCancelledError, execute_workflow


class RunWorkerManager:
    """Thread-pool worker manager executing workflow runs asynchronously from FastAPI."""

    def __init__(self, max_workers: int = 4) -> None:
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="langgraph-run")
        self._lock = threading.Lock()
        self._cancel_flags: Dict[str, threading.Event] = {}

    def submit_run(self, run_id: str) -> None:
        """Queue a WorkflowRun ID for background execution."""
        with self._lock:
            self._cancel_flags[run_id] = threading.Event()
        self._executor.submit(self._execute_run_job, run_id)

    def cancel_run(self, run_id: str) -> bool:
        """Signal cancellation for an active run."""
        with self._lock:
            ev = self._cancel_flags.get(run_id)
            if ev is not None:
                ev.set()
                return True
            return False

    def is_cancelled(self, run_id: str) -> bool:
        """Check whether cancellation has been requested."""
        with self._lock:
            ev = self._cancel_flags.get(run_id)
            return bool(ev and ev.is_set())

    def _execute_run_job(self, run_id: str) -> None:
        SessionLocal = get_session_factory()
        db = SessionLocal()
        try:
            run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
            if not run:
                return
            dataset = db.query(Dataset).filter(Dataset.id == run.dataset_id).first()
            profile_row = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == run.dataset_id).first()
            if not dataset:
                run.status = "failed"
                run.error_message = "Associated dataset not found."
                run.completed_at = datetime.now(timezone.utc)
                db.commit()
                return

            run.status = "running"
            run.started_at = datetime.now(timezone.utc)
            db.commit()

            column_mapping = profile_row.column_mapping_json if profile_row else {}

            def on_event(
                node_name: str,
                status_val: str,
                duration_ms: Optional[int],
                message: str,
                payload: Dict[str, Any],
            ) -> None:
                ev_db = SessionLocal()
                try:
                    ev_db.add(
                        NodeEvent(
                            run_id=run_id,
                            node_name=node_name,
                            status=status_val,
                            duration_ms=duration_ms,
                            message=message,
                            payload_json=payload,
                        )
                    )
                    ev_db.commit()
                finally:
                    ev_db.close()

            outcome = execute_workflow(
                run.spec_json,
                run_id=run.id,
                dataset_path=dataset.storage_path,
                file_format=dataset.file_format,
                column_mapping=column_mapping,
                filters=run.options_json.get("filters"),
                horizon=run.horizon_months,
                thread_id=run.thread_id,
                on_event=on_event,
                cancel_check=lambda: self.is_cancelled(run_id),
            )

            results = outcome["results"]
            charts_cfg = results.get("charts_config", [])

            existing_res = db.query(RunResult).filter(RunResult.run_id == run.id).first()
            if existing_res:
                existing_res.results_json = results
                existing_res.charts_config_json = charts_cfg
            else:
                db.add(
                    RunResult(
                        run_id=run.id,
                        results_json=results,
                        charts_config_json=charts_cfg,
                    )
                )

            run.status = "cancelled" if self.is_cancelled(run_id) else "completed"
            run.completed_at = datetime.now(timezone.utc)
            db.commit()

        except RunCancelledError as exc:
            db.rollback()
            run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
            if run:
                run.status = "cancelled"
                run.error_message = str(exc)
                run.completed_at = datetime.now(timezone.utc)
                db.commit()
        except Exception as exc:
            db.rollback()
            run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
            if run:
                run.status = "failed"
                run.error_message = str(exc)
                run.completed_at = datetime.now(timezone.utc)
                db.commit()
        finally:
            db.close()
            with self._lock:
                self._cancel_flags.pop(run_id, None)


_worker_manager: Optional[RunWorkerManager] = None


def get_worker_manager() -> RunWorkerManager:
    """Return singleton RunWorkerManager instance."""
    global _worker_manager
    if _worker_manager is None:
        _worker_manager = RunWorkerManager()
    return _worker_manager
