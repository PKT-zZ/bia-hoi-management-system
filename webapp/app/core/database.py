"""Database engine, session factory and SQLite integrity hooks."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import DB_PATH


class Base(DeclarativeBase):
    pass


def build_engine(db_path: str | None = None):
    target = db_path or DB_PATH
    url = f"sqlite:///{target}"
    engine = create_engine(
        url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    return engine


engine = build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_write_db(db=Depends(get_db)):
    # Reserve SQLite's writer before reading the state a mutation depends on.
    db.execute(text("BEGIN IMMEDIATE"))
    return db
