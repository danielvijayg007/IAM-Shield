
from sqlalchemy import URL, create_engine, text

from app.core.config import settings


DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=settings.postgres_user,
    password=settings.postgres_password.get_secret_value(),
    host="127.0.0.1",
    port=5433,
    database=settings.postgres_db,
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)


def test_database_connection() -> bool:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
