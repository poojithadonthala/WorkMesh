from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

InvitationStatus = Literal["active", "revoked"]
MembershipRequestStatus = Literal["pending", "approved", "rejected"]


class InvitationCreateRequest(BaseModel):
    # No expiry in MVP; body accepted as empty object.
    pass


class InvitationCreateResponse(BaseModel):
    id: UUID
    project_id: UUID
    code: str
    code_prefix: str
    status: InvitationStatus
    expires_at: datetime | None = None
    created_at: datetime
    created_by: UUID


class InvitationListItem(BaseModel):
    id: UUID
    project_id: UUID
    code_prefix: str
    status: InvitationStatus
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime
    last_used_at: datetime | None = None


class InvitationListResponse(BaseModel):
    items: list[InvitationListItem]
    limit: int
    offset: int


class InvitationRevokeResponse(BaseModel):
    id: UUID
    status: InvitationStatus
    revoked_at: datetime | None
    revoked_by: UUID | None


class RedeemInvitationRequest(BaseModel):
    code: str = Field(min_length=1, max_length=256)


class MembershipRequestUser(BaseModel):
    id: UUID
    email: str
    full_name: str


class MembershipRequestOut(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str | None = None
    requester: MembershipRequestUser | None = None
    status: MembershipRequestStatus
    requested_at: datetime
    resolved_at: datetime | None = None
    resolved_by: UUID | None = None
    message: str | None = None


class RedeemInvitationResponse(BaseModel):
    request: MembershipRequestOut
    already_member: bool = False
    message: str


class MembershipRequestListResponse(BaseModel):
    items: list[MembershipRequestOut]
    limit: int
    offset: int


class MembershipDecisionResponse(BaseModel):
    request: MembershipRequestOut
    membership: dict | None = None
    idempotent: bool | None = None
    message: str
