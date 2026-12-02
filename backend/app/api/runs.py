"""Workflow execution, SSE event streaming, results filtering, grounded Q&A, reports, and share links."""

import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import secrets
from typing import Any, AsyncGenerator, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
import pandas as pd
from sqlalchemy.orm import Session

from backend.app.api.deps import (
    enforce_ai_rate_limit,
    ensure_dataset_read_access,
    ensure_run_read_access,
    get_current_user,
    get_user_header_or_query,
    require_roles,
)
from backend.app.analytics.descriptive import (
    node_monthly_revenue,
    node_profit,
    node_regional,
    node_top_products,
    node_trends,
)
from backend.app.analytics.forecasting import run_rolling_origin_forecast
from backend.app.analytics.helpers import clear_run_dataframe, filter_dataframe, set_run_dataframe
from backend.app.analytics.risk import node_risk
from backend.app.analytics.scenarios import simulate_scenario
from backend.app.core.config import get_settings
from backend.app.db.session import get_db, get_session_factory
from backend.app.models.dataset import Dataset, DatasetProfile
from backend.app.models.run import NodeEvent, RunResult, ShareToken, WorkflowRun
from backend.app.models.user import User
from backend.app.schemas.run import (
    AskQuestionRequest,
    AskQuestionResponse,
    NodeEventOut,
    RunCreateRequest,
    RunResultsOut,
    ScenarioRequest,
    ShareLinkResponse,
    WorkflowRunOut,
)
from backend.app.services.audit import record_audit_event
from backend.app.services.qa import answer_question_from_results
from backend.app.services.reporting.html_report import build_html_report
from backend.app.services.reporting.narrative import generate_executive_narrative
from backend.app.services.reporting.pdf_report import build_pdf_report_bytes
from backend.app.services.reporting.xlsx_report import build_xlsx_report_bytes
from backend.app.services.storage import load_dataframe_from_path
from backend.app.services.worker import get_worker_manager
from backend.app.workflows.validator import validate_spec

router = APIRouter(tags=["runs"])

ALLOWED_CHART_IDS = {"forecast", "dashboard", "model_comparison"}


def _to_run_out(run: WorkflowRun, events: List[NodeEvent]) -> WorkflowRunOut:
    return WorkflowRunOut(
        id=run.id,
        dataset_id=run.dataset_id,
        workflow_spec_id=run.workflow_spec_id,
        owner_id=run.owner_id,
        org_id=run.org_id,
        thread_id=run.thread_id,
        status=run.status,
        horizon_months=run.horizon_months,
        planner_used=run.planner_used,
        spec=run.spec_json,
        options=run.options_json,
        error_message=run.error_message,
        started_at=run.started_at,
        completed_at=run.completed_at,
        created_at=run.created_at,
        events=[
            NodeEventOut(
                id=e.id,
                run_id=e.run_id,
                node_name=e.node_name,
                status=e.status,
                duration_ms=e.duration_ms,
                message=e.message,
                payload=e.payload_json,
                created_at=e.created_at,
            )
            for e in events
        ],
    )


def _extract_filter_options(results: Dict[str, Any]) -> Dict[str, Any]:
    monthly = results.get("monthly_series", [])
    return {
        "products": [p["name"] for p in results.get("product_breakdown", [])],
        "regions": [r["name"] for r in results.get("region_breakdown", [])],
        "min_date": monthly[0]["date"] if monthly else None,
        "max_date": monthly[-1]["date"] if monthly else None,
    }


@router.post("/runs", response_model=WorkflowRunOut, status_code=status.HTTP_201_CREATED)
def start_run(
    payload: RunCreateRequest,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> WorkflowRunOut:
    """Validate workflow spec and enqueue a LangGraph run on the background worker."""
    ds = db.query(Dataset).filter(Dataset.id == payload.dataset_id).first()
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    ensure_dataset_read_access(ds, current_user)

    spec_dict = {"nodes": payload.spec.nodes, "edges": payload.spec.edges}
    validation = validate_spec(spec_dict)
    if not validation.valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Workflow validation failed.", "errors": validation.errors},
        )

    run = WorkflowRun(
        dataset_id=ds.id,
        workflow_spec_id=payload.workflow_spec_id,
        owner_id=current_user.id,
        org_id=current_user.org_id,
        status="queued",
        horizon_months=payload.horizon,
        planner_used=payload.planner_used,
        spec_json=spec_dict,
        options_json=payload.options,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    record_audit_event(
        db,
        action="run.start",
        resource_type="workflow_run",
        resource_id=run.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"dataset_id": ds.id, "horizon": payload.horizon, "nodes": payload.spec.nodes},
    )

    get_worker_manager().submit_run(run.id)
    return _to_run_out(run, [])


@router.get("/runs", response_model=List[WorkflowRunOut])
def list_runs(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[WorkflowRunOut]:
    """List workflow runs visible to the caller (owned runs plus org synthetic samples)."""
    query = (
        db.query(WorkflowRun)
        .join(Dataset, Dataset.id == WorkflowRun.dataset_id)
        .filter(WorkflowRun.org_id == current_user.org_id)
    )
    if current_user.role != "admin":
        query = query.filter(
            (WorkflowRun.owner_id == current_user.id) | (Dataset.is_synthetic.is_(True))
        )
    runs = query.order_by(WorkflowRun.created_at.desc()).limit(100).all()
    return [_to_run_out(r, r.events) for r in runs]


@router.get("/runs/{run_id}", response_model=WorkflowRunOut)
def get_run(
    run_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowRunOut:
    """Fetch status and recorded node events for a specific run."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)
    return _to_run_out(run, run.events)


@router.post("/runs/{run_id}/cancel", response_model=WorkflowRunOut)
def cancel_run(
    run_id: str,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> WorkflowRunOut:
    """Cancel an active or queued workflow run."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    if current_user.role != "admin" and run.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the run owner or an admin may cancel a run.",
        )

    get_worker_manager().cancel_run(run.id)
    if run.status == "queued":
        run.status = "cancelled"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)

    record_audit_event(
        db,
        action="run.cancel",
        resource_type="workflow_run",
        resource_id=run.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
    )
    return _to_run_out(run, run.events)


@router.get("/runs/{run_id}/results", response_model=RunResultsOut)
def get_run_results(
    run_id: str,
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    product: Optional[str] = Query(default=None),
    region: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RunResultsOut:
    """Fetch computed analytics results, optionally recomputed over live dashboard filters."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    res_row = db.query(RunResult).filter(RunResult.run_id == run.id).first()
    if not res_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Results not ready (run status: {run.status}).",
        )

    base_results = dict(res_row.results_json)
    filter_options = _extract_filter_options(base_results)

    if not any([start_date, end_date, product, region]):
        return RunResultsOut(
            run_id=run.id,
            status=run.status,
            results=base_results,
            charts_config=res_row.charts_config_json,
            filter_options=filter_options,
        )

    ds = db.query(Dataset).filter(Dataset.id == run.dataset_id).first()
    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == run.dataset_id).first()
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset missing.")

    cleaned_file = Path(get_settings().CHARTS_DIR) / run.id / "cleaned.csv"
    if cleaned_file.exists():
        df = pd.read_csv(cleaned_file)
    else:
        df = load_dataframe_from_path(ds.storage_path, ds.file_format).drop_duplicates()

    mapping = prof.column_mapping_json if prof else {}
    filtered_df = filter_dataframe(
        df,
        mapping,
        {"start_date": start_date, "end_date": end_date, "product": product, "region": region},
    )
    if filtered_df.empty:
        return RunResultsOut(
            run_id=run.id,
            status=run.status,
            results={
                **base_results,
                "kpis": {**base_results.get("kpis", {}), "total_records": 0, "total_revenue": 0.0, "total_profit": 0.0},
                "monthly_series": [],
                "product_breakdown": [],
                "region_breakdown": [],
                "applied_filters": {"start_date": start_date, "end_date": end_date, "product": product, "region": region},
            },
            charts_config=res_row.charts_config_json,
            filter_options=filter_options,
        )

    temp_run_id = f"{run.id}-filter"
    set_run_dataframe(temp_run_id, filtered_df)
    try:
        state: Dict[str, Any] = {
            "run_id": temp_run_id,
            "column_mapping": mapping,
            "horizon": run.horizon_months,
            "results": {},
            "log": [],
            "warnings": [],
        }
        nodes_in_spec = set(run.spec_json.get("nodes", []))
        if "monthly_revenue" in nodes_in_spec:
            state.update(node_monthly_revenue(state))
        if "profit" in nodes_in_spec:
            state.update(node_profit(state))
        if "top_products" in nodes_in_spec:
            state.update(node_top_products(state))
        if "regional" in nodes_in_spec:
            state.update(node_regional(state))
        if "trends" in nodes_in_spec:
            state.update(node_trends(state))
        if "risk" in nodes_in_spec:
            state.update(node_risk(state))
        if "forecast" in nodes_in_spec and len(state["results"].get("monthly_series", [])) >= 6:
            idx = pd.to_datetime([r["date"] for r in state["results"]["monthly_series"]])
            s = pd.Series([float(r["value"]) for r in state["results"]["monthly_series"]], index=idx)
            fc_payload, _ = run_rolling_origin_forecast(s, horizon=run.horizon_months)
            state["results"]["forecast"] = fc_payload
        elif "forecast" in base_results:
            state["results"]["forecast"] = base_results["forecast"]

        merged = {
            **base_results,
            **state["results"],
            "applied_filters": {"start_date": start_date, "end_date": end_date, "product": product, "region": region},
        }
        return RunResultsOut(
            run_id=run.id,
            status=run.status,
            results=merged,
            charts_config=res_row.charts_config_json,
            filter_options=filter_options,
        )
    finally:
        clear_run_dataframe(temp_run_id)


@router.get("/runs/{run_id}/events")
async def stream_run_events(
    run_id: str,
    request: Request,
    current_user: User = Depends(get_user_header_or_query),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """Stream live node execution events via Server-Sent Events (SSE)."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    SessionLocal = get_session_factory()

    async def event_generator() -> AsyncGenerator[str, None]:
        last_event_id = 0
        while True:
            if await request.is_disconnected():
                break

            poll_db = SessionLocal()
            try:
                cur_run = poll_db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
                new_events = (
                    poll_db.query(NodeEvent)
                    .filter(NodeEvent.run_id == run_id, NodeEvent.id > last_event_id)
                    .order_by(NodeEvent.id.asc())
                    .all()
                )
                for ev in new_events:
                    last_event_id = ev.id
                    payload = {
                        "id": ev.id,
                        "run_id": ev.run_id,
                        "node_name": ev.node_name,
                        "status": ev.status,
                        "duration_ms": ev.duration_ms,
                        "message": ev.message,
                        "created_at": ev.created_at.isoformat(),
                    }
                    yield f"id: {ev.id}\nevent: node_event\ndata: {json.dumps(payload)}\n\n"

                if cur_run and cur_run.status in ("completed", "failed", "cancelled"):
                    done_payload = {
                        "run_id": cur_run.id,
                        "status": cur_run.status,
                        "error_message": cur_run.error_message,
                    }
                    yield f"event: done\ndata: {json.dumps(done_payload)}\n\n"
                    break
            finally:
                poll_db.close()

            await asyncio.sleep(0.25)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/runs/{run_id}/ask", response_model=AskQuestionResponse)
def ask_run_question(
    run_id: str,
    payload: AskQuestionRequest,
    _: None = Depends(enforce_ai_rate_limit),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AskQuestionResponse:
    """Answer a natural-language question strictly from stored results of a completed run."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    res_row = db.query(RunResult).filter(RunResult.run_id == run.id).first()
    if not res_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run results not available yet.")

    answer, cited = answer_question_from_results(payload.question, res_row.results_json)

    record_audit_event(
        db,
        action="run.ask",
        resource_type="workflow_run",
        resource_id=run.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"question": payload.question},
    )
    return AskQuestionResponse(
        run_id=run.id,
        question=payload.question,
        answer=answer,
        cited_metrics=cited,
        grounded_only=True,
    )


@router.post("/runs/{run_id}/scenario")
def run_scenario_simulation(
    run_id: str,
    payload: ScenarioRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Compute exact formula-based scenario impact from stored run results."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    res_row = db.query(RunResult).filter(RunResult.run_id == run.id).first()
    if not res_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run results not available yet.")

    return simulate_scenario(
        res_row.results_json,
        revenue_change_pct=payload.revenue_change_pct,
        expense_change_pct=payload.expense_change_pct,
    )


@router.get("/runs/{run_id}/charts/{chart_id}")
def get_run_chart_image(
    run_id: str,
    chart_id: str,
    current_user: User = Depends(get_user_header_or_query),
    db: Session = Depends(get_db),
) -> FileResponse:
    """Serve a generated chart PNG image safely from allowlisted chart IDs."""
    if chart_id not in ALLOWED_CHART_IDS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chart not found.")
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    chart_path = (Path(get_settings().CHARTS_DIR) / run.id / f"{chart_id}.png").resolve()
    if not chart_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chart image file missing.")
    return FileResponse(path=chart_path, media_type="image/png", filename=f"{run_id}_{chart_id}.png")


@router.get("/runs/{run_id}/report")
def download_run_report(
    run_id: str,
    format: str = Query(default="pdf", pattern="^(pdf|xlsx|html)$"),
    current_user: User = Depends(get_user_header_or_query),
    db: Session = Depends(get_db),
) -> Response:
    """Generate and download a matching PDF, Excel (XLSX), or HTML report for a completed run."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    res_row = db.query(RunResult).filter(RunResult.run_id == run.id).first()
    if not res_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run results not available yet.")

    ds = db.query(Dataset).filter(Dataset.id == run.dataset_id).first()
    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == run.dataset_id).first()
    dataset_name = ds.name if ds else "Dataset"
    profile_dict = prof.profile_json if prof else {}

    record_audit_event(
        db,
        action="report.download",
        resource_type="workflow_run",
        resource_id=run.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"format": format},
    )

    if format == "pdf":
        narrative = generate_executive_narrative(dataset_name, res_row.results_json)
        pdf_bytes = build_pdf_report_bytes(
            dataset_name=dataset_name,
            run_id=run.id,
            planner_used=run.planner_used,
            spec=run.spec_json,
            profile=profile_dict,
            results=res_row.results_json,
            narrative=narrative,
        )
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="analytics_report_{run.id[:8]}.pdf"'},
        )

    if format == "xlsx":
        xlsx_bytes = build_xlsx_report_bytes(
            dataset_name=dataset_name,
            run_id=run.id,
            planner_used=run.planner_used,
            results=res_row.results_json,
        )
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="analytics_report_{run.id[:8]}.xlsx"'},
        )

    narrative = generate_executive_narrative(dataset_name, res_row.results_json)
    html_content = build_html_report(
        dataset_name=dataset_name,
        run_id=run.id,
        planner_used=run.planner_used,
        spec=run.spec_json,
        results=res_row.results_json,
        narrative=narrative,
    )
    return HTMLResponse(
        content=html_content,
        headers={"Content-Disposition": f'inline; filename="analytics_report_{run.id[:8]}.html"'},
    )


@router.post("/runs/{run_id}/share", response_model=ShareLinkResponse, status_code=status.HTTP_201_CREATED)
def create_share_link(
    run_id: str,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> ShareLinkResponse:
    """Create a read-only shareable token for a completed workflow run."""
    run = db.query(WorkflowRun).filter(WorkflowRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found.")
    ensure_run_read_access(run, current_user)

    token_str = secrets.token_urlsafe(24)
    expires = datetime.now(timezone.utc) + timedelta(days=7)
    share = ShareToken(
        run_id=run.id,
        token=token_str,
        created_by=current_user.id,
        expires_at=expires,
    )
    db.add(share)
    db.commit()

    return ShareLinkResponse(
        token=token_str,
        run_id=run.id,
        share_url=f"/shared/{token_str}",
        expires_at=expires,
    )


@router.get("/share/{token}")
def get_shared_run_snapshot(token: str, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve a read-only run snapshot via share token without authentication."""
    share = db.query(ShareToken).filter(ShareToken.token == token).first()
    if not share:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Share link not found.")
    if share.expires_at:
        exp = share.expires_at if share.expires_at.tzinfo else share.expires_at.replace(tzinfo=timezone.utc)
        if exp < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="Share link has expired.")

    run = db.query(WorkflowRun).filter(WorkflowRun.id == share.run_id).first()
    res_row = db.query(RunResult).filter(RunResult.run_id == share.run_id).first()
    if not run or not res_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shared results unavailable.")
    ds = db.query(Dataset).filter(Dataset.id == run.dataset_id).first()

    return {
        "run_id": run.id,
        "dataset_name": ds.name if ds else "Dataset",
        "planner_used": run.planner_used,
        "spec": run.spec_json,
        "status": run.status,
        "completed_at": run.completed_at,
        "results": res_row.results_json,
    }
