
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models.authentication_attempt import AuthenticationAttempt
from app.models.user import User
from app.services.audit import record_audit_event


MAX_FAILED_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15


def authenticate_user(
    db: Session,
    identifier: str,
    password: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> User | None:

    normalized_identifier = identifier.strip()
    normalized_lower = normalized_identifier.lower()

    user = db.scalar(
        select(User)
        .where(
            (func.lower(User.username) == normalized_lower)
            | (func.lower(User.email) == normalized_lower)
        )
        .with_for_update()
    )

    now = datetime.now(timezone.utc)

    success = False
    failure_reason = None

    if user is None:
        failure_reason = "invalid_credentials"

    elif not user.is_active:
        failure_reason = "inactive_account"

    elif user.locked_until is not None and user.locked_until > now:
        failure_reason = "account_locked"

    else:
        # Clear an expired lockout before checking credentials.
        if user.locked_until is not None:
            user.locked_until = None
            user.failed_login_attempts = 0

        if not verify_password(password, user.password_hash):
            user.failed_login_attempts += 1
            failure_reason = "invalid_credentials"

            if user.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
                user.locked_until = now + timedelta(
                    minutes=LOCKOUT_DURATION_MINUTES
                )
                failure_reason = "account_locked"

        else:
            success = True
            user.failed_login_attempts = 0
            user.locked_until = None

    attempt = AuthenticationAttempt(
        user_id=user.id if user else None,
        username_or_email=normalized_identifier[:255],
        ip_address=ip_address,
        user_agent=user_agent,
        success=success,
        failure_reason=failure_reason,
    )

    if success:
        audit_action = "LOGIN_SUCCESS"
        audit_outcome = "SUCCESS"
    elif failure_reason == "account_locked":
        audit_action = "LOGIN_BLOCKED"
        audit_outcome = "FAILURE"
    elif failure_reason == "inactive_account":
        audit_action = "LOGIN_INACTIVE_ACCOUNT"
        audit_outcome = "FAILURE"
    else:
        audit_action = "LOGIN_FAILED"
        audit_outcome = "FAILURE"

    record_audit_event(
        db=db,
        action=audit_action,
        outcome=audit_outcome,
        actor_user_id=user.id if user else None,
        actor_username=user.username if user else None,
        target_type="USER",
        target_id=str(user.id) if user else None,
        ip_address=ip_address,
        details=f"Authentication result: {failure_reason or 'success'}",
    )

    try:
        db.add(attempt)
        db.commit()

        if success:
            db.refresh(user)

    except Exception:
        db.rollback()
        raise

    return user if success else None
