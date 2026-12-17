from __future__ import annotations

import pytest
from fastapi import HTTPException

from workmesh.auth.models import User
from workmesh.core.authorization import (
    can_manage_task,
    get_project_membership,
    require_project_manager,
    require_project_member,
    require_task_assignee,
)
from workmesh.projects.models import Project, ProjectMember
from workmesh.tasks.models import Task


def _mk_user(db, email: str) -> User:
    u = User(email=email, full_name=email.split("@")[0], password_hash="x", is_active=True)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _mk_project(db, owner: User) -> Project:
    p = Project(name="P", description="", created_by=owner.id)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def _mk_member(db, project: Project, user: User, role: str) -> ProjectMember:
    m = ProjectMember(project_id=project.id, user_id=user.id, role=role, source="direct_add")
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


def _mk_task(db, project: Project, owner: User, assignee: User) -> Task:
    t = Task(
        project_id=project.id,
        title="T",
        description="",
        assignee_id=assignee.id,
        status="todo",
        priority="low",
        created_by=owner.id,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


def test_cross_project_non_member_gets_404_not_403(db) -> None:
    owner = _mk_user(db, "owner@example.com")
    outsider = _mk_user(db, "outsider@example.com")
    project = _mk_project(db, owner)
    _mk_member(db, project, owner, "manager")

    with pytest.raises(HTTPException) as exc:
        require_project_member(db, project_id=project.id, user_id=outsider.id)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "NOT_FOUND"


def test_manager_required_allows_manager_denies_employee(db) -> None:
    owner = _mk_user(db, "m@example.com")
    employee = _mk_user(db, "e@example.com")
    project = _mk_project(db, owner)
    _mk_member(db, project, owner, "manager")
    _mk_member(db, project, employee, "employee")

    assert require_project_manager(db, project_id=project.id, user_id=owner.id).role == "manager"
    with pytest.raises(HTTPException) as exc:
        require_project_manager(db, project_id=project.id, user_id=employee.id)
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "FORBIDDEN"


def test_member_can_read_but_non_member_cannot(db) -> None:
    owner = _mk_user(db, "m2@example.com")
    member = _mk_user(db, "m3@example.com")
    other = _mk_user(db, "m4@example.com")
    project = _mk_project(db, owner)
    _mk_member(db, project, owner, "manager")
    _mk_member(db, project, member, "employee")

    assert get_project_membership(db, project_id=project.id, user_id=member.id) is not None
    assert get_project_membership(db, project_id=project.id, user_id=other.id) is None
    assert require_project_member(db, project_id=project.id, user_id=member.id).user_id == member.id
    with pytest.raises(HTTPException):
        require_project_member(db, project_id=project.id, user_id=other.id)


def test_assignee_only_update_permission_helper(db) -> None:
    owner = _mk_user(db, "o@example.com")
    assignee = _mk_user(db, "a@example.com")
    other = _mk_user(db, "x@example.com")
    project = _mk_project(db, owner)
    _mk_member(db, project, owner, "manager")
    _mk_member(db, project, assignee, "employee")
    _mk_member(db, project, other, "employee")
    task = _mk_task(db, project, owner, assignee)

    require_task_assignee(db, task=task, user_id=assignee.id)  # no raise
    with pytest.raises(HTTPException) as exc:
        require_task_assignee(db, task=task, user_id=other.id)
    assert exc.value.status_code == 403


def test_task_permission_matrix_manager_vs_employee(db) -> None:
    manager_user = _mk_user(db, "mgr@example.com")
    employee_user = _mk_user(db, "emp@example.com")
    project = _mk_project(db, manager_user)
    manager = _mk_member(db, project, manager_user, "manager")
    employee = _mk_member(db, project, employee_user, "employee")

    assert can_manage_task(manager) is True
    assert can_manage_task(employee) is False
