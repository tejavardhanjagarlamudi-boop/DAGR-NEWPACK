"""Workflow registry and strict spec validation endpoints."""

from typing import List

from fastapi import APIRouter, Depends

from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.schemas.workflow import RegistryNodeOut, WorkflowSpecInput, WorkflowValidateResponse
from backend.app.workflows.registry import NODE_CATALOG
from backend.app.workflows.validator import validate_spec

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("/registry", response_model=List[RegistryNodeOut])
def get_workflow_registry(_: User = Depends(get_current_user)) -> List[RegistryNodeOut]:
    """Return the approved analytics node catalog and dependency metadata."""
    return [RegistryNodeOut(**item) for item in NODE_CATALOG]


@router.post("/validate", response_model=WorkflowValidateResponse)
def validate_workflow_spec(
    spec: WorkflowSpecInput,
    _: User = Depends(get_current_user),
) -> WorkflowValidateResponse:
    """Validate a proposed JSON workflow spec against approved nodes, edges, cycles, and dependencies."""
    report = validate_spec({"nodes": spec.nodes, "edges": spec.edges})
    return WorkflowValidateResponse(
        ok=report.valid,
        errors=report.errors,
        execution_order=report.execution_order,
    )
