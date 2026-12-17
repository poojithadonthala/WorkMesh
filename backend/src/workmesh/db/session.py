from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

_engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None


def configure_engine(database_url: str) -> Engine:
    global _engine, SessionLocal
    _engine = create_engine(database_url, future=True, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, future=True)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        raise RuntimeError("Database engine is not configured. Call configure_engine() first.")
    return _engine


def get_sessionmaker() -> sessionmaker[Session]:
    if SessionLocal is None:
        raise RuntimeError("SessionLocal is not configured. Call configure_engine() first.")
    return SessionLocal


def get_db():
    sm = get_sessionmaker()
    db = sm()
    try:
        yield db
    finally:
        db.close()
