from __future__ import annotations

import logging
import os
from uuid import UUID

from fastapi import HTTPException
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from sqlalchemy.exc import SQLAlchemyError

from workmesh.config import settings
from workmesh.core.authorization import require_project_member
from workmesh.db.session import configure_engine, get_sessionmaker
from workmesh.mcp_tools.tools import (
    tool_get_open_tasks,
    tool_get_project_status,
    tool_get_recent_updates,
)

logger = logging.getLogger(__name__)


def create_mcp_server() -> FastMCP:
    mcp = FastMCP("workmesh-readonly")

    def get_user_id() -> UUID:
        value = os.environ.get("WORKMESH_MCP_USER_ID")

        if not value:
            raise ToolError(
                "MCP user configuration is missing. Contact the administrator."
            )

        try:
            return UUID(value)
        except ValueError:
            raise ToolError(
                "MCP user configuration is invalid. Contact the administrator."
            ) from None

    def execute_read(project_id: str, operation, limit: int | None = None):
        try:
            try:
                pid = UUID(project_id)
            except ValueError:
                raise ToolError("project_id must be a valid UUID.") from None

            user_id = get_user_id()

            with get_sessionmaker()() as db:
                require_project_member(
                    db,
                    project_id=pid,
                    user_id=user_id,
                )

                if limit is not None and not 1 <= limit <= 100:
                    raise ToolError("limit must be between 1 and 100.")

                kwargs = {
                    "db": db,
                    "project_id": str(pid),
                    "user_id": str(user_id),
                }

                if limit is not None:
                    kwargs["limit"] = limit

                return operation(**kwargs)

        except ToolError:
            raise

        except HTTPException as exc:
            if exc.status_code == 404:
                raise ToolError("Project not found or access denied.") from None

            if exc.status_code in (401, 403):
                raise ToolError("Access denied.") from None

            logger.warning("MCP authorization/service error: status=%s", exc.status_code)
            raise ToolError("WorkMesh request could not be completed.") from None

        except SQLAlchemyError:
            logger.exception("MCP database operation failed")
            raise ToolError("WorkMesh database operation failed.") from None

        except Exception:
            logger.exception("Unexpected MCP tool failure")
            raise ToolError("WorkMesh request failed unexpectedly.") from None

    @mcp.tool()
    def get_project_status(project_id: str) -> dict:
        """Get authorized project status and task summary."""
        return execute_read(project_id, tool_get_project_status)

    @mcp.tool()
    def get_open_tasks(project_id: str, limit: int = 50) -> dict:
        """List open project tasks with status, priority, and assignee."""
        return execute_read(project_id, tool_get_open_tasks, limit)

    @mcp.tool()
    def get_recent_updates(project_id: str, limit: int = 20) -> dict:
        """Get recent authorized task work updates."""
        return execute_read(project_id, tool_get_recent_updates, limit)

    return mcp


def main() -> None:
    configure_engine(settings.database_url)
    create_mcp_server().run(transport="stdio")


if __name__ == "__main__":
    main()