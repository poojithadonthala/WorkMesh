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

from workmesh.core.rate_limit import rate_limiter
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
    admin_sa_url = admin_uri.replace("postgresql://", "postgresql+psycopg2://")
    admin_engine = create_engine(admin_sa_url, future=True)
    try:
        with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            conn.execute(text(f"CREATE DATABASE {dbname}"))
    finally:
        admin_engine.dispose()

    db_uri = server.get_uri(database=dbname)
    sa_url = db_uri.replace("postgresql://", "postgresql+psycopg2://")
    prev_db_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = sa_url

    try:
        yield {"db_uri": db_uri, "sa_url": sa_url}
    finally:
        # Restore env
        if prev_db_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev_db_url

        # Best-effort cleanup
        try:
            server.cleanup()
        finally:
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
    rate_limiter.reset()

    def _override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    rate_limiter.reset()
