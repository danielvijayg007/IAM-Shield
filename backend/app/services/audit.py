
import uuid

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    action: str,
    outcome: str,
    actor_user_id: uuid.UUID | None = None,
    actor_username: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    ip_address: str | None = None,
    correlation_id: str | None = None,
    details: str | None = None,
) -> AuditLog:
    """Record a security or identity-management event."""

    if not action or not action.strip():
        raise ValueError("Audit action cannot be empty")

    if outcome not in {"SUCCESS", "FAILURE"}:
        raise ValueError("Outcome must be SUCCESS or FAILURE")

    audit_event = AuditLog(
        actor_user_id=actor_user_id,
        actor_username=actor_username,
        action=action.strip().upper(),
        target_type=target_type,
        target_id=target_id,
        outcome=outcome,
        ip_address=ip_address,
        correlation_id=correlation_id,
        details=details,
    )

    db.add(audit_event)
    db.flush()

    return audit_event
