
from app.db.session import SessionLocal
from app.services.rbac import (
    assign_default_permissions,
    seed_default_permissions,
    seed_default_roles,
)


def main() -> None:
    db = SessionLocal()

    try:
        print("Creating default IAM roles...")
        seed_default_roles(db)

        print("Creating default IAM permissions...")
        seed_default_permissions(db)

        print("Assigning permissions to roles...")
        assign_default_permissions(db)

        print("RBAC seeding completed successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
