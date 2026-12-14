from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from ..core.config import DATABASE_URL


class DatabaseConnectionError(RuntimeError):
    pass


def database_error_message(exc: SQLAlchemyError, operation: str) -> str:
    original = getattr(exc, "orig", exc)
    sqlstate = getattr(original, "sqlstate", None) or getattr(original, "pgcode", None)
    message = str(getattr(original, "args", [""])[0]).lower()
    if sqlstate == "28P01" or "password authentication failed" in message:
        return (
            "PostgreSQL rejected database authentication. Verify the database password "
            "and pooler username in Supabase; credentials are not logged."
        )
    error_type = type(original).__name__
    state_detail = f", SQLSTATE {sqlstate}" if sqlstate else ""
    if operation == "connectivity check":
        return (
            f"Database connectivity check failed ({error_type}{state_detail}). "
            "Verify the database endpoint, network access, and TLS configuration; credentials are not logged."
        )
    return (
        f"Database initialization failed ({error_type}{state_detail}). "
        "Check database permissions and schema availability; credentials are not logged."
    )


def parse_database_url(value: str) -> URL:
    url = make_url(value)
    if url.get_backend_name() == "postgresql":
        url = url.set(drivername="postgresql+psycopg")
        if url.host and url.host.endswith(".pooler.supabase.com"):
            if url.query.get("sslmode") != "require":
                raise ValueError("Supabase Session Pooler URLs must use sslmode=require.")
    return url


database_url = parse_database_url(DATABASE_URL)
connect_args = {"check_same_thread": False} if database_url.get_backend_name() == "sqlite" else {}
engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def check_database_connection() -> None:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()
    except SQLAlchemyError as exc:
        raise DatabaseConnectionError(database_error_message(exc, "connectivity check")) from None


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
