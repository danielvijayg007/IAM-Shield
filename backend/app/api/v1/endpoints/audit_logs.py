import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.dependencies import require_permission
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.audit import AuditLogListResponse


router = APIRouter()


@router.get(
    "/audit-logs",
    response_model=AuditLogListResponse,
)
def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    action: str | None = Query(default=None, min_length=1, max_length=100),
    outcome: str | None = Query(default=None, pattern="^(SUCCESS|FAILURE)$"),
    actor_username: str | None = Query(default=None, min_length=1, max_length=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("audit:read")),
):
    query = select(AuditLog)

    if action:
        query = query.where(
            func.lower(AuditLog.action) == action.strip().lower()
        )

    if outcome:
        query = query.where(AuditLog.outcome == outcome)

    if actor_username:
        query = query.where(
            func.lower(AuditLog.actor_username)
            == actor_username.strip().lower()
        )

    total = db.scalar(
        select(func.count()).select_from(query.subquery())
    ) or 0

    total_pages = math.ceil(total / page_size) if total else 0

    if total_pages and page > total_pages:
        raise HTTPException(
            status_code=404,
            detail="Requested audit log page does not exist",
        )

    logs = db.scalars(
        query.order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AuditLogListResponse(
        items=logs,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
