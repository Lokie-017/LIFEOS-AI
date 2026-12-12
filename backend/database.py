
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from backend.config import settings


BASE_DIR = Path(__file__).resolve().parent.parent

# Ensure the database directory exists.
(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)

database_url = settings.DATABASE_URL

if database_url.startswith("sqlite:///"):
    db_path = database_url.replace("sqlite:///", "", 1)

    if not Path(db_path).is_absolute():
        db_path = (BASE_DIR / db_path).resolve().as_posix()

    database_url = f"sqlite:///{db_path}"


engine = create_engine(
    database_url,
    connect_args={"check_same_thread": False}
    if database_url.startswith("sqlite")
    else {}
)

if database_url.startswith("sqlite"):
    @event.listens_for(Engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, connection_record):
        if dbapi_connection.__class__.__module__.startswith("sqlite3"):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def create_database():
    from backend import models

    Base.metadata.create_all(bind=engine)
