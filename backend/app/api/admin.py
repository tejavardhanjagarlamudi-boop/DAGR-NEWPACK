"""Admin endpoints: user role management, runtime LLM config, and audit log viewer."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.api.deps import require_roles
from backend.app.core.config import get_settings
from backend.app.db.session import get_db
from backend.app.models.run import AuditLog
from backend.app.models.user import User
from backend.app.schemas.admin import (
    AuditLogOut,
    RuntimeSettingsOut,
    RuntimeSettingsUpdate,
    UserRoleUpdate,
)
from backend.app.schemas.auth import UserOut
from backend.app.services.audit import record_audit_event

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=List[UserOut])
def list_users(
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[UserOut]:
    """List all users within the admin's organization."""
    users = db.query(User).filter(User.org_id == current_user.org_id).order_by(User.created_at.asc()).all()
    return [
        UserOut(
            id=u.id,
            email=u.email,
            full_name=u.full_name,
            role=u.role,
            org_id=u.org_id,
            is_active=u.is_active,
            created_at=u.created_at,
        )
        for u in users
    ]


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> UserOut:
    """Update a user's RBAC role or active status (admin only)."""
    target = db.query(User).filter(User.id == user_id, User.org_id == current_user.org_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active
    db.commit()
    db.refresh(target)

    record_audit_event(
        db,
        action="admin.user_update",
        resource_type="user",
        resource_id=target.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"role": target.role, "is_active": target.is_active},
    )
    return UserOut(
        id=target.id,
        email=target.email,
        full_name=target.full_name,
        role=target.role,
        org_id=target.org_id,
        is_active=target.is_active,
        created_at=target.created_at,
    )


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> List[AuditLogOut]:
    """Return latest audit trail entries for the admin's organization."""
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.org_id == current_user.org_id)
        .order_by(AuditLog.id.desc())
        .limit(limit)
        .all()
    )
    return [
        AuditLogOut(
            id=r.id,
            user_id=r.user_id,
            user_email=r.user_email,
            org_id=r.org_id,
            action=r.action,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            details=r.details_json,
            payload_hash=r.payload_hash,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.get("/settings", response_model=RuntimeSettingsOut)
def get_runtime_settings(_: User = Depends(require_roles("admin", "analyst", "viewer"))) -> RuntimeSettingsOut:
    """Return active LLM provider and default forecast settings."""
    settings = get_settings()
    model_map = {
        "rule_based": "deterministic-metadata-planner",
        "gemini": settings.GEMINI_MODEL,
        "openai": settings.OPENAI_MODEL,
        "anthropic": settings.ANTHROPIC_MODEL,
        "local": settings.LOCAL_LLM_MODEL,
    }
    return RuntimeSettingsOut(
        llm_provider=settings.LLM_PROVIDER,
        llm_model=model_map.get(settings.LLM_PROVIDER, "deterministic-metadata-planner"),
        default_forecast_horizon=settings.DEFAULT_FORECAST_HORIZON,
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        available_providers=["rule_based", "gemini", "openai", "anthropic", "local"],
    )


@router.put("/settings", response_model=RuntimeSettingsOut)
def update_runtime_settings(
    payload: RuntimeSettingsUpdate,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> RuntimeSettingsOut:
    """Update active LLM provider or forecast default horizon (admin only)."""
    settings = get_settings()
    if payload.llm_provider is not None:
        settings.LLM_PROVIDER = payload.llm_provider
    if payload.default_forecast_horizon is not None:
        settings.DEFAULT_FORECAST_HORIZON = payload.default_forecast_horizon

    record_audit_event(
        db,
        action="admin.settings_update",
        resource_type="settings",
        resource_id="runtime",
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={
            "llm_provider": settings.LLM_PROVIDER,
            "default_forecast_horizon": settings.DEFAULT_FORECAST_HORIZON,
        },
    )
    return get_runtime_settings(current_user)
