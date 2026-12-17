"""Aggregate model imports so SQLAlchemy metadata is fully populated."""

from workmesh.auth.models import User  # noqa: F401
from workmesh.knowledge.models import Document  # noqa: F401
from workmesh.projects.invitation_models import ProjectInvitation  # noqa: F401
from workmesh.projects.membership_models import ProjectMembershipRequest  # noqa: F401
from workmesh.projects.models import Project, ProjectMember  # noqa: F401
from workmesh.tasks.models import Task  # noqa: F401
from workmesh.updates.models import Evidence, WorkUpdate, WorkUpdateComment  # noqa: F401

__all__ = [
    "User",
    "Project",
    "ProjectMember",
    "ProjectInvitation",
    "ProjectMembershipRequest",
    "Task",
    "WorkUpdate",
    "Evidence",
    "WorkUpdateComment",
    "Document",
]
