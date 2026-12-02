"""WorkflowSpec ORM model."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class WorkflowSpec(Base):
    """Persisted JSON workflow specification proposed by planner or edited by user."""

    __tablename__ = "workflow_specs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, default="Planned Workflow")
    nl_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    spec_json: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False)
    planner_used: Mapped[str] = mapped_column(String(64), nullable=False, default="rule_based")
    planner_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validation_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    validation_errors_json: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
