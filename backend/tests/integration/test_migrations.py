from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError


def _admin_sa_url(sa_url: str) -> str:
    return make_url(sa_url).set(database="postgres").render_as_string(hide_password=False)


def _db_sa_url(sa_url: str, dbname: str) -> str:
    return make_url(sa_url).set(database=dbname).render_as_string(hide_password=False)


@pytest.mark.integration
def test_alembic_upgrade_and_constraints(pg_server: dict[str, str]) -> None:
    """Run real Alembic migrations on a temporary pgserver Postgres and verify key constraints."""
    backend_dir = Path(__file__).resolve().parents[2]
    dbname = "workmesh_migration_test"
    admin_engine = create_engine(_admin_sa_url(pg_server["sa_url"]), isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {dbname}"))
        conn.execute(text(f"CREATE DATABASE {dbname}"))
    admin_engine.dispose()

    db_url = _db_sa_url(pg_server["sa_url"], dbname)
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"alembic upgrade failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )

    engine = create_engine(db_url, future=True)
    with engine.begin() as conn:
        # tables exist
        tables = set(
            conn.execute(
                text(
                    """
                    SELECT table_name FROM information_schema.tables
                    WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                    """
                )
            )
            .scalars()
            .all()
        )
        assert {
            "users",
            "projects",
            "project_members",
            "project_invitations",
            "project_membership_requests",
            "tasks",
            "work_updates",
            "evidence",
            "documents",
            "alembic_version",
        }.issubset(tables)

        user_columns = set(
            conn.execute(
                text(
                    "SELECT column_name FROM information_schema.columns "
                    "WHERE table_schema='public' AND table_name='users'"
                )
            )
            .scalars()
            .all()
        )
        assert "designation" in user_columns
        assert "employee_id" in user_columns

        # unique email
        conn.execute(
            text(
                "INSERT INTO users "
                "(id,email,full_name,password_hash,is_active,created_at,updated_at) "
                "VALUES (gen_random_uuid(),'a@example.com','A','hash',true,now(),now())"
            )
        )
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users "
                    "(id,email,full_name,password_hash,is_active,created_at,updated_at) "
                    "VALUES (gen_random_uuid(),'a@example.com','B','hash',true,now(),now())"
                )
            )

    # Constraint checks in fresh connections/transactions.
    with engine.begin() as conn:
        user1 = conn.execute(text("SELECT id FROM users WHERE email='a@example.com'")).scalar_one()
        user2 = conn.execute(
            text(
                "INSERT INTO users "
                "(id,email,full_name,password_hash,is_active,created_at,updated_at) "
                "VALUES (gen_random_uuid(),'b@example.com','B','hash',true,now(),now()) "
                "RETURNING id"
            )
        ).scalar_one()
        project = conn.execute(
            text(
                "INSERT INTO projects (id,name,description,created_by,created_at,updated_at) "
                "VALUES (gen_random_uuid(),'P','',:uid,now(),now()) RETURNING id"
            ),
            {"uid": user1},
        ).scalar_one()
        conn.execute(
            text(
                "INSERT INTO project_members (id,project_id,user_id,role,joined_at,source) "
                "VALUES (gen_random_uuid(),:p,:u,'manager',now(),'creator')"
            ),
            {"p": project, "u": user1},
        )

    # duplicate membership should fail (unique project_id,user_id)
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO project_members "
                    "(id,project_id,user_id,role,joined_at,source) "
                    "VALUES (gen_random_uuid(),:p,:u,'employee',now(),'direct_add')"
                ),
                {"p": project, "u": user1},
            )

    # pending membership request partial unique: two pending rows for same pair must fail
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO project_membership_requests "
                "(id,project_id,requester_user_id,status,requested_at) "
                "VALUES (gen_random_uuid(),:p,:u,'pending',now())"
            ),
            {"p": project, "u": user2},
        )
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO project_membership_requests "
                    "(id,project_id,requester_user_id,status,requested_at) "
                    "VALUES (gen_random_uuid(),:p,:u,'pending',now())"
                ),
                {"p": project, "u": user2},
            )

    # evidence must have reference_url or document_text
    with engine.begin() as conn:
        task_id = conn.execute(
            text(
                "INSERT INTO tasks "
                "(id,project_id,title,description,assignee_id,status,priority,created_by,"
                "created_at,updated_at) "
                "VALUES (gen_random_uuid(),:p,'T','',:u,'todo','low',:c,now(),now()) "
                "RETURNING id"
            ),
            {"p": project, "u": user1, "c": user1},
        ).scalar_one()
        update_id = conn.execute(
            text(
                "INSERT INTO work_updates "
                "(id,project_id,task_id,author_id,completed_work,current_work,status,"
                "priority,blocker,next_step,created_at) "
                "VALUES (gen_random_uuid(),:p,:t,:a,'done','now','todo','low','none','next',"
                "now()) RETURNING id"
            ),
            {"p": project, "t": task_id, "a": user1},
        ).scalar_one()
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO evidence "
                    "(id,project_id,work_update_id,submitted_by,reference_url,"
                    "document_text,verification_status,created_at) "
                    "VALUES (gen_random_uuid(),:p,:wu,:u,NULL,NULL,'unverified',now())"
                ),
                {"p": project, "wu": update_id, "u": user1},
            )

    engine.dispose()
