"""Workflow validation and registry schemas."""

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class WorkflowSpecInput(BaseModel):
    nodes: List[str] = Field(min_length=1)
    edges: List[List[str]] = Field(default_factory=list)


class WorkflowValidateResponse(BaseModel):
    ok: bool
    errors: List[str] = Field(default_factory=list)
    execution_order: List[str] = Field(default_factory=list)


class RegistryNodeOut(BaseModel):
    id: str
    label: str
    category: str
    description: str
    depends_on: List[str]
    required_roles: List[str]
