
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.dependencies import require_permission
from app.core.security import hash_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate
from app.services.audit import record_audit_event


router = APIRouter()


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    existing_username = db.scalar(
        select(User).where(User.username == user_data.username)
    )

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username is already registered",
        )

    existing_email = db.scalar(
        select(User).where(User.email == str(user_data.email))
    )

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    new_user = User(
        username=user_data.username,
        email=str(user_data.email),
        full_name=user_data.full_name,
        password_hash=hash_password(user_data.password),
        is_active=True,
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered",
        )

    return new_user


@router.get(
    "/users",
    response_model=list[UserResponse],
)
def list_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("users:read")
    ),
):
    users = db.scalars(
        select(User).order_by(User.created_at.desc())
    ).all()

    return users


@router.put(
    "/users/{user_id}",
    response_model=UserResponse,
)
def update_user(
    user_id: uuid.UUID,
    user_data: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("users:update")
    ),
):
    target_user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    update_data = user_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="At least one field must be provided",
        )

    if any(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Update fields cannot be null",
        )

    if "email" in update_data:
        new_email = str(update_data["email"]).strip().lower()

        existing_email = db.scalar(
            select(User).where(
                func.lower(User.email) == new_email,
                User.id != user_id,
            )
        )

        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )

        update_data["email"] = new_email

    changed_fields = []

    for field, value in update_data.items():
        if getattr(target_user, field) != value:
            setattr(target_user, field, value)
            changed_fields.append(field)

    if not changed_fields:
        return target_user

    client_ip = request.client.host if request.client else None

    try:
        record_audit_event(
            db=db,
            action="USER_UPDATED",
            outcome="SUCCESS",
            actor_user_id=current_user.id,
            actor_username=current_user.username,
            target_type="USER",
            target_id=str(target_user.id),
            ip_address=client_ip,
            details="Updated fields: " + ", ".join(sorted(changed_fields)),
        )

        db.commit()
        db.refresh(target_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username or email is already registered",
        )

    return target_user


@router.patch(
    "/users/{user_id}/deactivate",
    response_model=UserResponse,
)
def deactivate_user(
    user_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("users:delete")
    ),
):
    target_user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User account is already inactive",
        )

    target_user.is_active = False
    client_ip = request.client.host if request.client else None

    try:
        record_audit_event(
            db=db,
            action="USER_DEACTIVATED",
            outcome="SUCCESS",
            actor_user_id=current_user.id,
            actor_username=current_user.username,
            target_type="USER",
            target_id=str(target_user.id),
            ip_address=client_ip,
            details="User account deactivated",
        )

        db.commit()
        db.refresh(target_user)

    except Exception:
        db.rollback()
        raise

    return target_user


@router.patch(
    "/users/{user_id}/reactivate",
    response_model=UserResponse,
)
def reactivate_user(
    user_id: uuid.UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_permission("users:delete")
    ),
):
    target_user = db.scalar(
        select(User).where(User.id == user_id)
    )

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User account is already active",
        )

    target_user.is_active = True
    client_ip = request.client.host if request.client else None

    try:
        record_audit_event(
            db=db,
            action="USER_REACTIVATED",
            outcome="SUCCESS",
            actor_user_id=current_user.id,
            actor_username=current_user.username,
            target_type="USER",
            target_id=str(target_user.id),
            ip_address=client_ip,
            details="User account reactivated",
        )

        db.commit()
        db.refresh(target_user)

    except Exception:
        db.rollback()
        raise

    return target_user
