from fastapi import FastAPI, HTTPException

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.audit_logs import router as audit_logs_router
from app.core.database import test_database_connection


app = FastAPI(
    title="IAM Shield",
    description="Identity and Access Management Platform",
    version="1.0.0",
)

app.include_router(users_router, prefix="/api/v1", tags=["Users"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(audit_logs_router, prefix="/api/v1", tags=["Audit Logs"])


@app.get("/")
def root():
    return {
        "application": "IAM Shield",
        "message": "Identity and Access Management Platform",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {
        "application": "IAM Shield",
        "status": "ok",
    }


@app.get("/health/database")
def database_health_check():
    try:
        test_database_connection()
        return {
            "application": "IAM Shield",
            "database": "PostgreSQL",
            "status": "connected",
        }
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database connection failed",
        )
