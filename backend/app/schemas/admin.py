"""Admin and audit log schemas."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from backend.app.schemas.auth import UserRole


class UserRoleUpdate(BaseModel):
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    org_id: str
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    details: Dict[str, Any]
    payload_hash: str
    created_at: datetime


class RuntimeSettingsOut(BaseModel):
    llm_provider: str
    llm_model: str
    default_forecast_horizon: int
    max_upload_size_mb: int
    available_providers: List[str]


class RuntimeSettingsUpdate(BaseModel):
    llm_provider: Optional[str] = Field(default=None, pattern="^(rule_based|gemini|openai|anthropic|local)$")
    default_forecast_horizon: Optional[int] = Field(default=None, ge=1, le=24)
