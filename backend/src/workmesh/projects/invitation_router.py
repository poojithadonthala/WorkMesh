from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from workmesh.api.deps import get_current_user
from workmesh.auth.models import User
from workmesh.core.rate_limit import RateLimitRule, enforce_rate_limit
from workmesh.db.session import get_db
from workmesh.projects import service
from workmesh.projects.invitation_schemas import (
    InvitationCreateRequest,
    InvitationCreateResponse,
    InvitationListItem,
    InvitationListResponse,
    InvitationRevokeResponse,
    MembershipDecisionResponse,
    MembershipRequestListResponse,
    MembershipRequestOut,
    MembershipRequestUser,
    RedeemInvitationRequest,
    RedeemInvitationResponse,
)

router = APIRouter(tags=["invitations"])
INVITE_REDEEM_RATE_LIMIT = RateLimitRule(name="invitation_redeem", limit=10, window_seconds=60)
INVITE_CREATE_RATE_LIMIT = RateLimitRule(name="invitation_create", limit=20, window_seconds=60)


@router.post(
    "/api/v1/projects/{project_id}/invitations",
    response_model=InvitationCreateResponse,
    status_code=201,
)
def create_invitation(
    project_id: UUID,
    _payload: InvitationCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    enforce_rate_limit(request, INVITE_CREATE_RATE_LIMIT, str(current_user.id), str(project_id))
    inv, plaintext = service.create_project_invitation(
        db, project_id=project_id, actor_user_id=current_user.id
    )
    return InvitationCreateResponse(
        id=inv.id,
        project_id=inv.project_id,
        code=plaintext,
        code_prefix=inv.code_prefix,
        status=inv.status,  # type: ignore[arg-type]
        expires_at=inv.expires_at,
        created_at=inv.created_at,
        created_by=inv.created_by,
    )


@router.get("/api/v1/projects/{project_id}/invitations", response_model=InvitationListResponse)
def list_invitations(
    project_id: UUID,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = service.list_project_invitations(
        db, project_id=project_id, actor_user_id=current_user.id, limit=limit, offset=offset
    )
    return InvitationListResponse(
        items=[
            InvitationListItem(
                id=r.id,
                project_id=r.project_id,
                code_prefix=r.code_prefix,
                status=r.status,  # type: ignore[arg-type]
                expires_at=r.expires_at,
                revoked_at=r.revoked_at,
                created_at=r.created_at,
                last_used_at=r.last_used_at,
            )
            for r in rows
        ],
        limit=limit,
        offset=offset,
    )


@router.post(
    "/api/v1/projects/{project_id}/invitations/{invitation_id}/revoke",
    response_model=InvitationRevokeResponse,
)
def revoke_invitation(
    project_id: UUID,
    invitation_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    inv = service.revoke_project_invitation(
        db, project_id=project_id, invitation_id=invitation_id, actor_user_id=current_user.id
    )
    return InvitationRevokeResponse(
        id=inv.id, status=inv.status, revoked_at=inv.revoked_at, revoked_by=inv.revoked_by
    )


@router.post("/api/v1/invitations/redeem", response_model=RedeemInvitationResponse, status_code=201)
def redeem_invitation(
    payload: RedeemInvitationRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    enforce_rate_limit(request, INVITE_REDEEM_RATE_LIMIT, str(current_user.id))
    req, project, already_member = service.redeem_invitation_code(
        db, code=payload.code, requester=current_user
    )
    return RedeemInvitationResponse(
        request=MembershipRequestOut(
            id=req.id,
            project_id=req.project_id,
            project_name=project.name,
            status=req.status,  # type: ignore[arg-type]
            requested_at=req.requested_at,
            resolved_at=req.resolved_at,
            resolved_by=req.resolved_by,
        ),
        project={"id": str(project.id), "name": project.name},
        already_member=already_member,
        message=(
            "Membership request submitted. A project manager must approve it "
            "before you can access the project."
        ),
    )


@router.get(
    "/api/v1/projects/{project_id}/membership-requests",
    response_model=MembershipRequestListResponse,
)
def list_project_membership_requests(
    project_id: UUID,
    status: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = service.list_project_membership_requests(
        db,
        project_id=project_id,
        actor_user_id=current_user.id,
        status=status,
        limit=limit,
        offset=offset,
    )
    items = []
    for req, user, project in rows:
        items.append(
            MembershipRequestOut(
                id=req.id,
                project_id=req.project_id,
                project_name=project.name,
                requester=MembershipRequestUser(
                    id=user.id, email=user.email, full_name=user.full_name
                ),
                status=req.status,
                requested_at=req.requested_at,
                resolved_at=req.resolved_at,
                resolved_by=req.resolved_by,
            )
        )
    return MembershipRequestListResponse(items=items, limit=limit, offset=offset)


@router.get("/api/v1/me/membership-requests", response_model=MembershipRequestListResponse)
def list_my_membership_requests(
    status: str | None = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = service.list_my_membership_requests(
        db, requester_user_id=current_user.id, status=status, limit=limit, offset=offset
    )
    items = [
        MembershipRequestOut(
            id=req.id,
            project_id=req.project_id,
            project_name=project.name,
            status=req.status,
            requested_at=req.requested_at,
            resolved_at=req.resolved_at,
            resolved_by=req.resolved_by,
        )
        for req, project in rows
    ]
    return MembershipRequestListResponse(items=items, limit=limit, offset=offset)


@router.post(
    "/api/v1/projects/{project_id}/membership-requests/{request_id}/approve",
    response_model=MembershipDecisionResponse,
)
def approve_membership_request(
    project_id: UUID,
    request_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req, project, requester, member, idempotent = service.approve_membership_request(
        db, project_id=project_id, request_id=request_id, actor_user_id=current_user.id
    )
    return MembershipDecisionResponse(
        request=MembershipRequestOut(
            id=req.id,
            project_id=req.project_id,
            requester=MembershipRequestUser(
                id=requester.id, email=requester.email, full_name=requester.full_name
            ),
            status=req.status,
            requested_at=req.requested_at,
            resolved_at=req.resolved_at,
            resolved_by=req.resolved_by,
        ),
        membership=(
            {
                "id": str(member.id),
                "project_id": str(member.project_id),
                "user_id": str(member.user_id),
                "role": member.role,
                "joined_at": member.joined_at.isoformat(),
            }
            if member
            else None
        ),
        idempotent=idempotent,
        message="Membership request approved. User is now an active project member."
        if not idempotent
        else "Membership request is already approved.",
    )


@router.post(
    "/api/v1/projects/{project_id}/membership-requests/{request_id}/reject",
    response_model=MembershipDecisionResponse,
)
def reject_membership_request(
    project_id: UUID,
    request_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req, project, requester = service.reject_membership_request(
        db, project_id=project_id, request_id=request_id, actor_user_id=current_user.id
    )
    return MembershipDecisionResponse(
        request=MembershipRequestOut(
            id=req.id,
            project_id=req.project_id,
            requester=MembershipRequestUser(
                id=requester.id, email=requester.email, full_name=requester.full_name
            ),
            status=req.status,
            requested_at=req.requested_at,
            resolved_at=req.resolved_at,
            resolved_by=req.resolved_by,
        ),
        membership=None,
        idempotent=False,
        message="Membership request rejected.",
    )
