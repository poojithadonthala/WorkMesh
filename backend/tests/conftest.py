from __future__ import annotations

import os
import shutil
import tempfile
from collections.abc import Generator

import pgserver
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

# Import Base first, then models so metadata is populated for create_all().
from workmesh.db.base import Base

try:
    from workmesh import models  # noqa: F401
except Exception:
    # Models may not exist yet during early setup stages.
    models = None  # type: ignore

from workmesh.db.session import get_db
from workmesh.main import app


@pytest.fixture(scope="session")
def pg_server() -> Generator[dict[str, str], None, None]:
    """Provision a temporary local PostgreSQL (pgserver) for tests only.

    PostgreSQL remains the application database. This fixture is test-only and
    must not be used as a production dependency.
    """
    tmpdir = tempfile.mkdtemp(prefix="workmesh-pg-")
    server = pgserver.get_server(tmpdir, cleanup_mode="stop")
    dbname = "workmesh_test"

    # Create the test database via the default postgres database.
    admin_uri = server.get_uri()
    admin_sa_url = admin_uri.replace("postgresql://", "postgresql+psycopg2://", 1)
    admin_engine = create_engine(admin_sa_url, isolation_level="AUTOCOMMIT", future=True)
    with admin_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE {dbname}"))
    admin_engine.dispose()

    uri = server.get_uri(database=dbname)
    sa_url = uri.replace("postgresql://", "postgresql+psycopg2://", 1)
    os.environ["DATABASE_URL"] = sa_url
    try:
        yield {"uri": uri, "sa_url": sa_url, "tmpdir": tmpdir, "dbname": dbname}
    finally:
        try:
            server.cleanup()
        except Exception:
            pass
        shutil.rmtree(tmpdir, ignore_errors=True)


@pytest.fixture(scope="session")
def engine(pg_server: dict[str, str]):
    eng = create_engine(pg_server["sa_url"], future=True)
    with eng.connect() as conn:
        conn.execute(text("SELECT 1"))
    yield eng
    eng.dispose()


@pytest.fixture(scope="session")
def SessionLocal(engine):
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


@pytest.fixture()
def db(engine, SessionLocal) -> Generator[Session, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db: Session) -> Generator[TestClient, None, None]:
    def _override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
