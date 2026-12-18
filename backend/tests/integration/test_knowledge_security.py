from __future__ import annotations

import pytest
from fastapi import HTTPException

from workmesh.auth.models import User
from workmesh.core.authorization import require_project_member
from workmesh.projects.models import Project


def test_non_member_cannot_access_project_knowledge(db):
    owner = User(
        email="owner-knowledge@test.local",
        full_name="Owner",
        password_hash="x",
        is_active=True,
    )
    outsider = User(
        email="outsider-knowledge@test.local",
        full_name="Outsider",
        password_hash="x",
        is_active=True,
    )
    db.add_all([owner, outsider])
    db.commit()
    db.refresh(owner)
    db.refresh(outsider)

    project = Project(name="Private Knowledge", description="", created_by=owner.id)
    db.add(project)
    db.commit()
    db.refresh(project)

    with pytest.raises(HTTPException):
        require_project_member(
            db,
            project_id=project.id,
            user_id=outsider.id,
        )
