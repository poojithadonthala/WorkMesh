from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.errors import conflict, forbidden, http_error, not_found
from workmesh.core.security import normalize_email
from workmesh.projects.invitation_models import ProjectInvitation
from workmesh.projects.invitation_security import create_invitation_code, hash_invitation_code
from workmesh.projects.membership_models import ProjectMembershipRequest
from workmesh.projects.models import Project, ProjectMember


def _project_or_404(db: Session, project_id: UUID) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise not_found("Project not found.")
    return project


def _membership(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember | None:
    return db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id, ProjectMember.user_id == user_id
        )
    ).scalar_one_or_none()


def require_project_member(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember:
    _project_or_404(db, project_id)
    m = _membership(db, project_id=project_id, user_id=user_id)
    if not m:
        # hide existence from non-members
        raise not_found("Project not found.")
    return m


def require_project_manager(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember:
    m = require_project_member(db, project_id=project_id, user_id=user_id)
    if m.role != "manager":
        raise forbidden("Manager role is required for this action.")
    return m


def create_project(
    db: Session, *, creator: User, name: str, description: str = ""
) -> tuple[Project, ProjectMember]:
    name = name.strip()
    description = (description or "").strip()
    if not name:
        raise http_error(
            400,
            "Validation failed",
            "VALIDATION_ERROR",
            [{"field": "name", "message": "Project name is required"}],
        )
    project = Project(name=name, description=description, created_by=creator.id)
    db.add(project)
    db.flush()
    membership = ProjectMember(
        project_id=project.id,
        user_id=creator.id,
        role="manager",
        joined_via_invitation_id=None,
        source="creator",
    )
    db.add(membership)
    db.commit()
    db.refresh(project)
    db.refresh(membership)
    return project, membership


def list_projects_for_user(
    db: Session, *, user_id: UUID, limit: int = 20, offset: int = 0
) -> list[tuple[Project, str]]:
    rows = db.execute(
        select(Project, ProjectMember.role)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .where(ProjectMember.user_id == user_id)
        .order_by(Project.created_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [(row[0], row[1]) for row in rows]


def get_project_for_member(db: Session, *, project_id: UUID, user_id: UUID) -> tuple[Project, str]:
    membership = require_project_member(db, project_id=project_id, user_id=user_id)
    project = _project_or_404(db, project_id)
    return project, membership.role


def list_project_members(
    db: Session, *, project_id: UUID, user_id: UUID, limit: int = 20, offset: int = 0
):
    require_project_member(db, project_id=project_id, user_id=user_id)
    rows = db.execute(
        select(ProjectMember, User)
        .join(User, User.id == ProjectMember.user_id)
        .where(ProjectMember.project_id == project_id)
        .order_by(ProjectMember.joined_at.asc())
        .limit(limit)
        .offset(offset)
    ).all()
    return rows


def add_project_member_direct(
    db: Session, *, project_id: UUID, actor_user_id: UUID, email: str, role: str
) -> tuple[ProjectMember, User, bool]:
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    normalized = normalize_email(email)
    user = db.execute(select(User).where(User.email == normalized)).scalar_one_or_none()
    if not user:
        raise not_found("No registered user was found for that email.")
    existing = _membership(db, project_id=project_id, user_id=user.id)
    if existing:
        raise conflict("User is already a project member.", "ALREADY_MEMBER")
    member = ProjectMember(project_id=project_id, user_id=user.id, role=role, source="direct_add")
    db.add(member)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _membership(db, project_id=project_id, user_id=user.id)
        if existing:
            raise conflict("User is already a project member.", "ALREADY_MEMBER") from None
        raise
    db.refresh(member)
    return member, user, False


# Invitations / membership requests


def _get_invitation_by_code(db: Session, *, code: str) -> ProjectInvitation | None:
    # hash lookup only; never compare/store plaintext
    code_hash = hash_invitation_code(code)
    return db.execute(
        select(ProjectInvitation).where(ProjectInvitation.code_hash == code_hash)
    ).scalar_one_or_none()


def create_project_invitation(
    db: Session, *, project_id: UUID, actor_user_id: UUID
) -> tuple[ProjectInvitation, str]:
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    pair = create_invitation_code()
    inv = ProjectInvitation(
        project_id=project_id,
        created_by=actor_user_id,
        code_hash=pair.code_hash,
        code_prefix=pair.code_prefix,
        status="active",
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv, pair.plaintext_code


def list_project_invitations(
    db: Session, *, project_id: UUID, actor_user_id: UUID, limit: int = 20, offset: int = 0
):
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    return (
        db.execute(
            select(ProjectInvitation)
            .where(ProjectInvitation.project_id == project_id)
            .order_by(ProjectInvitation.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )


def revoke_project_invitation(
    db: Session, *, project_id: UUID, invitation_id: UUID, actor_user_id: UUID
) -> ProjectInvitation:
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    inv = db.execute(
        select(ProjectInvitation).where(
            ProjectInvitation.id == invitation_id, ProjectInvitation.project_id == project_id
        )
    ).scalar_one_or_none()
    if not inv:
        raise not_found("Invitation not found.")
    if inv.status == "revoked":
        return inv
    inv.status = "revoked"
    inv.revoked_at = datetime.now(UTC)
    inv.revoked_by = actor_user_id
    db.add(inv)
    db.commit()
    db.refresh(inv)
    return inv


def redeem_invitation_code(
    db: Session, *, code: str, requester: User
) -> tuple[ProjectMembershipRequest, Project, bool]:
    code = (code or "").strip()
    if not code:
        raise http_error(
            400,
            "Validation failed",
            "VALIDATION_ERROR",
            [{"field": "code", "message": "Invitation code is required"}],
        )
    # generic 404 for invalid/unknown/revoked/expired/malformed
    inv = _get_invitation_by_code(db, code=code)
    if not inv or inv.status != "active":
        raise http_error(
            404,
            "Invitation code was not found. Check the code and try again.",
            "INVITATION_NOT_FOUND",
        )
    if inv.expires_at and inv.expires_at <= datetime.now(UTC):
        raise http_error(
            404,
            "Invitation code was not found. Check the code and try again.",
            "INVITATION_NOT_FOUND",
        )

    project = _project_or_404(db, inv.project_id)
    existing_member = _membership(db, project_id=project.id, user_id=requester.id)
    if existing_member:
        raise conflict("You are already a member of this project.", "ALREADY_MEMBER")
    pending = db.execute(
        select(ProjectMembershipRequest).where(
            ProjectMembershipRequest.project_id == project.id,
            ProjectMembershipRequest.requester_user_id == requester.id,
            ProjectMembershipRequest.status == "pending",
        )
    ).scalar_one_or_none()
    if pending:
        raise conflict(
            "A pending membership request already exists for this project.",
            "PENDING_REQUEST_EXISTS",
        )

    req = ProjectMembershipRequest(
        project_id=project.id,
        requester_user_id=requester.id,
        invitation_id=inv.id,
        status="pending",
        requested_at=datetime.now(UTC),
    )
    inv.last_used_at = datetime.now(UTC)
    db.add(req)
    db.add(inv)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        # race: recheck pending/member
        if _membership(db, project_id=project.id, user_id=requester.id):
            raise conflict("You are already a member of this project.", "ALREADY_MEMBER") from None
        pending2 = db.execute(
            select(ProjectMembershipRequest).where(
                ProjectMembershipRequest.project_id == project.id,
                ProjectMembershipRequest.requester_user_id == requester.id,
                ProjectMembershipRequest.status == "pending",
            )
        ).scalar_one_or_none()
        if pending2:
            raise conflict(
                "A pending membership request already exists for this project.",
                "PENDING_REQUEST_EXISTS",
            ) from None
        raise
    db.refresh(req)
    return req, project, False


def list_my_membership_requests(
    db: Session,
    *,
    requester_user_id: UUID,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
):
    stmt = (
        select(ProjectMembershipRequest, Project)
        .join(Project, Project.id == ProjectMembershipRequest.project_id)
        .where(ProjectMembershipRequest.requester_user_id == requester_user_id)
    )
    if status:
        stmt = stmt.where(ProjectMembershipRequest.status == status)
    stmt = stmt.order_by(ProjectMembershipRequest.requested_at.desc()).limit(limit).offset(offset)
    return db.execute(stmt).all()


def list_project_membership_requests(
    db: Session,
    *,
    project_id: UUID,
    actor_user_id: UUID,
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
):
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    stmt = (
        select(ProjectMembershipRequest, User, Project)
        .join(User, User.id == ProjectMembershipRequest.requester_user_id)
        .join(Project, Project.id == ProjectMembershipRequest.project_id)
        .where(ProjectMembershipRequest.project_id == project_id)
    )
    if status:
        stmt = stmt.where(ProjectMembershipRequest.status == status)
    stmt = stmt.order_by(ProjectMembershipRequest.requested_at.desc()).limit(limit).offset(offset)
    return db.execute(stmt).all()


def approve_membership_request(
    db: Session, *, project_id: UUID, request_id: UUID, actor_user_id: UUID
):
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    req = db.execute(
        select(ProjectMembershipRequest).where(
            ProjectMembershipRequest.id == request_id,
            ProjectMembershipRequest.project_id == project_id,
        )
    ).scalar_one_or_none()
    if not req:
        raise not_found("Membership request not found.")
    project = _project_or_404(db, project_id)
    requester = db.get(User, req.requester_user_id)
    if requester is None:
        raise not_found("Membership request not found.")

    existing = _membership(db, project_id=project_id, user_id=req.requester_user_id)
    if req.status == "approved":
        # idempotent approval success
        return req, project, requester, existing, True
    if req.status != "pending":
        raise conflict("Only pending membership requests can be approved.", "REQUEST_NOT_PENDING")

    if existing:
        # member exists but request row still pending (edge) - mark approved idempotently-ish
        req.status = "approved"
        req.resolved_at = datetime.now(UTC)
        req.resolved_by = actor_user_id
        req.resolution_note = "Approved; membership already existed."
        db.add(req)
        db.commit()
        db.refresh(req)
        return req, project, requester, existing, True

    member = ProjectMember(
        project_id=project_id,
        user_id=req.requester_user_id,
        role="employee",
        joined_via_invitation_id=req.invitation_id,
        source="invitation_request",
    )
    req.status = "approved"
    req.resolved_at = datetime.now(UTC)
    req.resolved_by = actor_user_id
    req.resolution_note = "Approved"
    db.add(member)
    db.add(req)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _membership(db, project_id=project_id, user_id=req.requester_user_id)
        req2 = db.get(ProjectMembershipRequest, request_id)
        if existing and req2 and req2.status == "approved":
            return req2, project, requester, existing, True
        raise
    db.refresh(req)
    db.refresh(member)
    return req, project, requester, member, False


def reject_membership_request(
    db: Session, *, project_id: UUID, request_id: UUID, actor_user_id: UUID, note: str | None = None
):
    require_project_manager(db, project_id=project_id, user_id=actor_user_id)
    req = db.execute(
        select(ProjectMembershipRequest).where(
            ProjectMembershipRequest.id == request_id,
            ProjectMembershipRequest.project_id == project_id,
        )
    ).scalar_one_or_none()
    if not req:
        raise not_found("Membership request not found.")
    if req.status != "pending":
        raise conflict("Only pending membership requests can be rejected.", "REQUEST_NOT_PENDING")
    project = _project_or_404(db, project_id)
    requester = db.get(User, req.requester_user_id)
    if requester is None:
        raise not_found("Membership request not found.")
    req.status = "rejected"
    req.resolved_at = datetime.now(UTC)
    req.resolved_by = actor_user_id
    req.resolution_note = (note or "Rejected").strip()[:500]
    db.add(req)
    db.commit()
    db.refresh(req)
    return req, project, requester
