"""Persistent audit logging service with SHA-256 payload hashing."""

import hashlib
import json
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from backend.app.models.run import AuditLog


def compute_payload_hash(data: Any) -> str:
    """Compute deterministic SHA-256 hash for audit payloads."""
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def record_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[str] = None,
    user_email: Optional[str] = None,
    org_id: str = "default-org",
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Persist an audit trail entry in the database."""
    payload = details or {}
    entry = AuditLog(
        user_id=user_id,
        user_email=user_email,
        org_id=org_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details_json=payload,
        payload_hash=compute_payload_hash({"action": action, "resource_id": resource_id, "details": payload}),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry
