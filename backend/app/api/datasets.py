"""Dataset upload, listing, preview, profiling, column mapping, and workflow planning routes."""

import logging
import math
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.ai.planner import plan_workflow
from backend.app.api.deps import (
    enforce_ai_rate_limit,
    ensure_dataset_mapping_access,
    ensure_dataset_read_access,
    ensure_dataset_write_access,
    get_current_user,
    require_roles,
)
from backend.app.db.session import get_db
from backend.app.models.dataset import Dataset, DatasetProfile
from backend.app.models.user import User
from backend.app.models.workflow import WorkflowSpec
from backend.app.schemas.dataset import (
    ColumnMappingUpdate,
    DatasetDetailOut,
    DatasetOut,
    DatasetPreviewOut,
    DatasetProfileOut,
    PlanRequest,
    PlanResponse,
)
from backend.app.services.audit import record_audit_event
from backend.app.services.scanner import scan_dataframe
from backend.app.services.storage import load_dataframe_from_path, validate_and_store_upload
from backend.app.workflows.validator import validate_spec

router = APIRouter(prefix="/datasets", tags=["datasets"])
logger = logging.getLogger(__name__)


def _to_dataset_out(ds: Dataset) -> DatasetOut:
    return DatasetOut(
        id=ds.id,
        owner_id=ds.owner_id,
        org_id=ds.org_id,
        name=ds.name,
        description=ds.description,
        original_filename=ds.original_filename,
        file_format=ds.file_format,
        file_size_bytes=ds.file_size_bytes,
        row_count=ds.row_count,
        column_count=ds.column_count,
        quality_score=ds.quality_score,
        is_synthetic=ds.is_synthetic,
        status=ds.status,
        created_at=ds.created_at,
    )


def _get_dataset_or_404(db: Session, dataset_id: str) -> Dataset:
    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    return ds


@router.post("", response_model=DatasetDetailOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
    is_synthetic: bool = Form(default=False),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> DatasetDetailOut:
    """Upload a CSV/XLSX/JSON dataset, scan columns & quality, and persist dataset + profile."""
    content = await file.read()
    dataset_id = str(uuid.uuid4())
    try:
        safe_name, fmt, storage_path, df = validate_and_store_upload(
            file.filename or "dataset.csv", content, dataset_id=dataset_id
        )
    except HTTPException as exc:
        logger.warning("Dataset upload rejected (%s): %s", file.filename, exc.detail)
        raise

    profile, mapping, quality_score, warnings = scan_dataframe(df, safe_name)

    dataset = Dataset(
        id=dataset_id,
        owner_id=current_user.id,
        org_id=current_user.org_id,
        name=(name or Path(safe_name).stem).strip(),
        description=description,
        original_filename=safe_name,
        file_format=fmt,
        file_size_bytes=len(content),
        storage_path=storage_path,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        quality_score=quality_score,
        is_synthetic=is_synthetic,
        status="ready",
    )
    profile_row = DatasetProfile(
        dataset_id=dataset_id,
        profile_json=profile,
        column_mapping_json=mapping,
        quality_score=quality_score,
        warnings_json=warnings,
    )
    db.add(dataset)
    db.add(profile_row)
    db.commit()
    db.refresh(dataset)
    db.refresh(profile_row)

    record_audit_event(
        db,
        action="dataset.upload",
        resource_type="dataset",
        resource_id=dataset.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"filename": safe_name, "rows": dataset.row_count, "columns": dataset.column_count},
    )

    return DatasetDetailOut(
        **_to_dataset_out(dataset).model_dump(),
        profile=DatasetProfileOut(
            dataset_id=dataset.id,
            profile=profile_row.profile_json,
            column_mapping=profile_row.column_mapping_json,
            quality_score=profile_row.quality_score,
            warnings=profile_row.warnings_json,
            updated_at=profile_row.updated_at,
        ),
    )


@router.get("", response_model=List[DatasetOut])
def list_datasets(
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[DatasetOut]:
    """List datasets accessible to the current user."""
    query = db.query(Dataset).filter(Dataset.org_id == current_user.org_id)
    if current_user.role != "admin":
        query = query.filter((Dataset.owner_id == current_user.id) | (Dataset.is_synthetic.is_(True)))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter((Dataset.name.ilike(pattern)) | (Dataset.original_filename.ilike(pattern)))
    rows = query.order_by(Dataset.created_at.desc()).all()
    return [_to_dataset_out(r) for r in rows]


@router.get("/{dataset_id}", response_model=DatasetDetailOut)
def get_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetDetailOut:
    """Retrieve dataset metadata and profile."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_read_access(ds, current_user)
    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == ds.id).first()
    prof_out = (
        DatasetProfileOut(
            dataset_id=ds.id,
            profile=prof.profile_json,
            column_mapping=prof.column_mapping_json,
            quality_score=prof.quality_score,
            warnings=prof.warnings_json,
            updated_at=prof.updated_at,
        )
        if prof
        else None
    )
    return DatasetDetailOut(**_to_dataset_out(ds).model_dump(), profile=prof_out)


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewOut)
def preview_dataset(
    dataset_id: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetPreviewOut:
    """Return paginated preview rows of an uploaded dataset."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_read_access(ds, current_user)
    df = load_dataframe_from_path(ds.storage_path, ds.file_format)
    total_rows = int(len(df))
    slice_df = df.iloc[offset : offset + limit].copy()

    records: List[Dict[str, Any]] = []
    for raw_rec in slice_df.to_dict(orient="records"):
        clean_rec: Dict[str, Any] = {}
        for k, v in raw_rec.items():
            if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
                clean_rec[str(k)] = None
            else:
                clean_rec[str(k)] = v
        records.append(clean_rec)

    return DatasetPreviewOut(
        dataset_id=ds.id,
        columns=[str(c) for c in df.columns],
        rows=records,
        total_rows=total_rows,
        offset=offset,
        limit=limit,
    )


@router.get("/{dataset_id}/profile", response_model=DatasetProfileOut)
def get_dataset_profile(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetProfileOut:
    """Return column-level profile, quality score, warnings, and role mapping."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_read_access(ds, current_user)
    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == ds.id).first()
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset profile not found.")
    return DatasetProfileOut(
        dataset_id=ds.id,
        profile=prof.profile_json,
        column_mapping=prof.column_mapping_json,
        quality_score=prof.quality_score,
        warnings=prof.warnings_json,
        updated_at=prof.updated_at,
    )


@router.put("/{dataset_id}/column-mapping", response_model=DatasetProfileOut)
def update_column_mapping(
    dataset_id: str,
    payload: ColumnMappingUpdate,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> DatasetProfileOut:
    """Update user-editable column-role mapping and re-scan profile metadata."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_mapping_access(ds, current_user)

    df = load_dataframe_from_path(ds.storage_path, ds.file_format)
    profile, mapping, quality_score, warnings = scan_dataframe(
        df, ds.original_filename, existing_mapping=payload.column_mapping
    )

    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == ds.id).first()
    if not prof:
        prof = DatasetProfile(
            dataset_id=ds.id,
            profile_json=profile,
            column_mapping_json=mapping,
            quality_score=quality_score,
            warnings_json=warnings,
        )
        db.add(prof)
    else:
        prof.profile_json = profile
        prof.column_mapping_json = mapping
        prof.quality_score = quality_score
        prof.warnings_json = warnings

    ds.quality_score = quality_score
    db.commit()
    db.refresh(prof)

    record_audit_event(
        db,
        action="dataset.column_mapping_update",
        resource_type="dataset",
        resource_id=ds.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"column_mapping": mapping},
    )

    return DatasetProfileOut(
        dataset_id=ds.id,
        profile=prof.profile_json,
        column_mapping=prof.column_mapping_json,
        quality_score=prof.quality_score,
        warnings=prof.warnings_json,
        updated_at=prof.updated_at,
    )


@router.post("/{dataset_id}/plan", response_model=PlanResponse)
def plan_dataset_workflow(
    dataset_id: str,
    payload: PlanRequest,
    _: None = Depends(enforce_ai_rate_limit),
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> PlanResponse:
    """Propose a validated JSON workflow spec from dataset metadata (LLM or rule-based fallback)."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_read_access(ds, current_user)
    prof = db.query(DatasetProfile).filter(DatasetProfile.dataset_id == ds.id).first()
    if not prof:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset profile not found.")

    plan_out = plan_workflow(
        prof.profile_json,
        column_mapping=prof.column_mapping_json,
        nl_prompt=payload.nl_prompt,
        provider_override=payload.provider,
    )
    validation = validate_spec(plan_out.spec)

    wf = WorkflowSpec(
        dataset_id=ds.id,
        owner_id=current_user.id,
        name=f"Workflow for {ds.name}",
        nl_prompt=payload.nl_prompt,
        spec_json=plan_out.spec,
        planner_used=plan_out.planner_used,
        planner_reason=plan_out.planner_reason,
        validation_ok=validation.valid,
        validation_errors_json=validation.errors,
    )
    db.add(wf)
    db.commit()
    db.refresh(wf)

    record_audit_event(
        db,
        action="workflow.plan",
        resource_type="workflow_spec",
        resource_id=wf.id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"dataset_id": ds.id, "planner_used": plan_out.planner_used, "nodes": plan_out.spec.get("nodes")},
    )

    return PlanResponse(
        workflow_id=wf.id,
        dataset_id=ds.id,
        spec=plan_out.spec,
        planner_used=plan_out.planner_used,
        planner_reason=plan_out.planner_reason,
        validation_ok=validation.valid,
        validation_errors=validation.errors,
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(require_roles("admin", "analyst")),
    db: Session = Depends(get_db),
) -> None:
    """Delete an uploaded dataset and its stored file."""
    ds = _get_dataset_or_404(db, dataset_id)
    ensure_dataset_mapping_access(ds, current_user)

    storage_path = Path(ds.storage_path)
    ds_name = ds.original_filename
    db.delete(ds)
    db.commit()

    if storage_path.exists() and storage_path.is_file():
        try:
            storage_path.unlink()
        except OSError:
            pass

    record_audit_event(
        db,
        action="dataset.delete",
        resource_type="dataset",
        resource_id=dataset_id,
        user_id=current_user.id,
        user_email=current_user.email,
        org_id=current_user.org_id,
        details={"filename": ds_name},
    )
