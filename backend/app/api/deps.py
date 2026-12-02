"""FastAPI authentication, RBAC, ownership, and rate-limit dependencies."""

from typing import Callable, Optional

from fastapi import Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session, object_session

from backend.app.core.config import get_settings
from backend.app.core.rate_limit import SlidingWindowRateLimiter, build_rate_limit_key
from backend.app.core.security import decode_token
from backend.app.db.session import get_db
from backend.app.models.dataset import Dataset
from backend.app.models.run import WorkflowRun
from backend.app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)
_ai_rate_limiter: SlidingWindowRateLimiter | None = None


def get_ai_rate_limiter() -> SlidingWindowRateLimiter:
    """Return singleton sliding-window rate limiter for AI endpoints."""
    global _ai_rate_limiter
    if _ai_rate_limiter is None:
        _ai_rate_limiter = SlidingWindowRateLimiter(
            max_requests=get_settings().LLM_RATE_LIMIT_PER_MINUTE,
            window_seconds=60,
        )
    return _ai_rate_limiter


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate caller via Bearer JWT and return active User ORM record."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired authentication token: {exc}",
        ) from exc

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )
    return user


def get_user_header_or_query(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate caller from Bearer header or `?token=` query param (for SSE/img/download)."""
    raw_token = credentials.credentials if credentials and credentials.credentials else token
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials required.",
        )
    try:
        payload = decode_token(raw_token, expected_type="access")
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired authentication token: {exc}",
        ) from exc

    user = db.query(User).filter(User.id == payload.get("sub")).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found or inactive.",
        )
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Build dependency enforcing RBAC role membership."""

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' lacks permission for this action.",
            )
        return current_user

    return _checker


def enforce_ai_rate_limit(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> None:
    """Rate-limit LLM-backed planner and Q&A endpoints per user."""
    limiter = get_ai_rate_limiter()
    limiter.check(build_rate_limit_key(request, current_user.id))


def ensure_dataset_read_access(dataset: Dataset, user: User) -> None:
    """Ensure caller owns the dataset or is an admin in the same org."""
    if user.role == "admin" and dataset.org_id == user.org_id:
        return
    if dataset.owner_id != user.id and not (dataset.org_id == user.org_id and user.role in ("analyst", "viewer") and dataset.is_synthetic):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to dataset.",
        )


def ensure_dataset_write_access(dataset: Dataset, user: User) -> None:
    """Ensure caller can mutate/delete the dataset (`admin` in org or `analyst` owner)."""
    if user.role == "viewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers have read-only access.",
        )
    if user.role == "admin" and dataset.org_id == user.org_id:
        return
    if dataset.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the dataset owner or an admin may modify this dataset.",
        )


def ensure_dataset_mapping_access(dataset: Dataset, user: User) -> None:
    """Allow owner, org admin, or org analyst editing shared synthetic sample mappings."""
    if user.role == "viewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers have read-only access.",
        )
    if user.role == "admin" and dataset.org_id == user.org_id:
        return
    if dataset.owner_id == user.id:
        return
    if user.role == "analyst" and dataset.org_id == user.org_id and dataset.is_synthetic:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only the dataset owner or an admin may modify this dataset.",
    )


def ensure_run_read_access(run: WorkflowRun, user: User) -> None:
    """Ensure caller owns the run, is an org admin, or is reading a shared synthetic sample run."""
    if user.role == "admin" and run.org_id == user.org_id:
        return
    if run.owner_id == user.id:
        return
    sess = object_session(run)
    if sess is not None and run.org_id == user.org_id and user.role in ("analyst", "viewer"):
        ds = sess.query(Dataset).filter(Dataset.id == run.dataset_id).first()
        if ds is not None and ds.is_synthetic:
            return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access denied to workflow run.",
    )
