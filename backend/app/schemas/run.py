"""Workflow run, results, SSE events, Q&A, scenario, and sharing schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from backend.app.schemas.workflow import WorkflowSpecInput


class RunFilters(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    product: Optional[str] = None
    region: Optional[str] = None


class RunCreateRequest(BaseModel):
    dataset_id: str
    spec: WorkflowSpecInput
    horizon: int = Field(default=6, ge=1, le=24)
    planner_used: str = Field(default="custom", max_length=64)
    workflow_spec_id: Optional[str] = None
    options: Dict[str, Any] = Field(default_factory=dict)


class NodeEventOut(BaseModel):
    id: int
    run_id: str
    node_name: str
    status: str
    duration_ms: Optional[int] = None
    message: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class WorkflowRunOut(BaseModel):
    id: str
    dataset_id: str
    workflow_spec_id: Optional[str] = None
    owner_id: str
    org_id: str
    thread_id: str
    status: str
    horizon_months: int
    planner_used: str
    spec: Dict[str, Any]
    options: Dict[str, Any]
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    events: List[NodeEventOut] = Field(default_factory=list)


class RunResultsOut(BaseModel):
    run_id: str
    status: str
    results: Dict[str, Any]
    charts_config: List[Dict[str, Any]]
    filter_options: Dict[str, Any] = Field(default_factory=dict)


class AskQuestionRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class AskQuestionResponse(BaseModel):
    run_id: str
    question: str
    answer: str
    cited_metrics: Dict[str, Any] = Field(default_factory=dict)
    grounded_only: bool = True


class ScenarioRequest(BaseModel):
    revenue_change_pct: float = Field(default=0.0, ge=-90.0, le=500.0)
    expense_change_pct: float = Field(default=0.0, ge=-90.0, le=500.0)


class ShareLinkResponse(BaseModel):
    token: str
    run_id: str
    share_url: str
    expires_at: Optional[datetime] = None
