# IAM Shield

IAM Shield is a role-based Identity and Access Management application built with FastAPI and PostgreSQL.

## Technology Stack
- Python
- FastAPI
- PostgreSQL 16
- SQLAlchemy
- Alembic
- JWT authentication
- Argon2 password hashing
- Docker Compose

## Features
- User registration and authentication
- JWT access-token generation and validation
- Argon2 password hashing
- Role-based access control (RBAC)
- Permission-based API authorization
- Failed-login tracking and temporary account lockout
- Audit logging and paginated audit-log retrieval
- Database schema migrations with Alembic

## Default Roles
- SUPER_ADMIN
- IAM_ADMIN
- SECURITY_ANALYST
- EMPLOYEE

## Local Development
1. Clone the repository.
2. Create a Python virtual environment.
3. Install dependencies using requirements.txt.
4. Copy .env.example to .env and configure your local credentials.
5. Start PostgreSQL using Docker Compose.
6. Apply migrations using Alembic.
7. Start the API using Uvicorn.

API documentation: http://127.0.0.1:8000/docs

## Security
Never commit .env files, credentials, tokens, or private keys.

## Project Status
Under active development. Tested in a local development environment. Not yet production-ready.
