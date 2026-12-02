"""Dataset, profile, preview, and column-mapping Pydantic schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DatasetOut(BaseModel):
    id: str
    owner_id: str
    org_id: str
    name: str
    description: Optional[str] = None
    original_filename: str
    file_format: str
    file_size_bytes: int
    row_count: int
    column_count: int
    quality_score: float
    is_synthetic: bool
    status: str
    created_at: datetime


class DatasetDetailOut(DatasetOut):
    profile: Optional["DatasetProfileOut"] = None


class DatasetProfileOut(BaseModel):
    dataset_id: str
    profile: Dict[str, Any]
    column_mapping: Dict[str, str]
    quality_score: float
    warnings: List[Dict[str, Any]]
    updated_at: datetime


class DatasetPreviewOut(BaseModel):
    dataset_id: str
    columns: List[str]
    rows: List[Dict[str, Any]]
    total_rows: int
    offset: int
    limit: int


class ColumnMappingUpdate(BaseModel):
    column_mapping: Dict[str, str] = Field(
        default_factory=dict,
        description="Mapping from semantic role (date, revenue, cost, product, region, customer_id) to column name",
    )


class PlanRequest(BaseModel):
    nl_prompt: Optional[str] = Field(default=None, max_length=1000)
    provider: Optional[str] = Field(default=None, max_length=32)


class PlanResponse(BaseModel):
    workflow_id: str
    dataset_id: str
    spec: Dict[str, Any]
    planner_used: str
    planner_reason: Optional[str] = None
    validation_ok: bool
    validation_errors: List[str] = Field(default_factory=list)
