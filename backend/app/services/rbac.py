
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.permission import Permission
from app.models.role import Role


DEFAULT_ROLES = {
    "SUPER_ADMIN": "Full administration of the IAM platform",
    "IAM_ADMIN": "Identity and access administration",
    "SECURITY_ANALYST": "Security monitoring and audit visibility",
    "EMPLOYEE": "Basic employee self-service access",
}


DEFAULT_PERMISSIONS = {
    "users:create": "Create user accounts",
    "users:read": "View user accounts",
    "users:update": "Update user accounts",
    "users:delete": "Deactivate or delete user accounts",
    "roles:create": "Create roles",
    "roles:read": "View role definitions",
    "roles:update": "Update role definitions",
    "roles:delete": "Delete roles",
    "roles:assign": "Assign roles to users",
    "permissions:read": "View permission definitions",
    "audit:read": "View audit records",
    "security:monitor": "View security monitoring information",
    "access_reviews:read": "View access reviews",
    "access_reviews:approve": "Approve access reviews",
}


def seed_default_roles(db: Session) -> None:
    """Create default role definitions if they do not exist."""

    for name, description in DEFAULT_ROLES.items():
        existing_role = db.scalar(
            select(Role).where(Role.name == name)
        )

        if existing_role is None:
            db.add(
                Role(
                    name=name,
                    description=description,
                )
            )

    db.commit()


def seed_default_permissions(db: Session) -> None:
    """Create default permission definitions if they do not exist."""

    for name, description in DEFAULT_PERMISSIONS.items():
        existing_permission = db.scalar(
            select(Permission).where(Permission.name == name)
        )

        if existing_permission is None:
            db.add(
                Permission(
                    name=name,
                    description=description,
                )
            )

    db.commit()

ROLE_PERMISSION_MAP = {
    "SUPER_ADMIN": [
        "users:create",
        "users:read",
        "users:update",
        "users:delete",
        "roles:create",
        "roles:read",
        "roles:update",
        "roles:delete",
        "roles:assign",
        "permissions:read",
        "audit:read",
        "security:monitor",
        "access_reviews:read",
        "access_reviews:approve",
    ],
    "IAM_ADMIN": [
        "users:create",
        "users:read",
        "users:update",
        "roles:read",
        "roles:assign",
        "permissions:read",
        "access_reviews:read",
    ],
    "SECURITY_ANALYST": [
        "users:read",
        "roles:read",
        "permissions:read",
        "audit:read",
        "security:monitor",
        "access_reviews:read",
    ],
    "EMPLOYEE": [],
}



def assign_default_permissions(db: Session) -> None:
    """Synchronize each role with its predefined permissions."""

    for role_name, permission_names in ROLE_PERMISSION_MAP.items():
        role = db.scalar(
            select(Role).where(Role.name == role_name)
        )

        if role is None:
            raise ValueError(
                f"Role '{role_name}' does not exist. Seed roles first."
            )

        permissions = list(
            db.scalars(
                select(Permission).where(
                    Permission.name.in_(permission_names)
                )
            ).all()
        ) if permission_names else []

        found_names = {permission.name for permission in permissions}
        missing_names = set(permission_names) - found_names

        if missing_names:
            raise ValueError(
                f"Missing permissions for {role_name}: "
                f"{', '.join(sorted(missing_names))}"
            )

        role.permissions = permissions

    db.commit()
