"""MCP read-only tool tests (direct function calls, mocked DB/service where needed)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from workmesh.mcp_tools import tools as mcp_tools
from workmesh.mcp_tools.server import create_mcp_server

PROJECT_ID = "00000000-0000-0000-0000-000000000001"
USER_ID = "00000000-0000-0000-0000-000000000002"


def test_mcp_server_registers_all_readonly_tools():
    server = create_mcp_server()
    registered = server._tool_manager._tools

    assert "get_project_status" in registered
    assert "get_open_tasks" in registered
    assert "get_recent_updates" in registered
    assert len(registered) == 3


def test_mcp_open_tasks_requires_project_membership():
    db = MagicMock()

    with patch(
        "workmesh.mcp_tools.tools.require_project_member",
        side_effect=HTTPException(status_code=404, detail="Project not found."),
    ):
        with pytest.raises(HTTPException) as exc:
            mcp_tools.tool_get_open_tasks(db, project_id=PROJECT_ID, user_id=USER_ID)

    assert exc.value.status_code == 404


def test_mcp_open_tasks_excludes_completed_and_respects_limit():
    db = MagicMock()
    tasks = [
        SimpleNamespace(
            id="task-1",
            title="Open task",
            status="todo",
            priority="high",
            assignee_id=None,
        ),
        SimpleNamespace(
            id="task-2",
            title="Completed task",
            status="completed",
            priority="low",
            assignee_id=None,
        ),
        SimpleNamespace(
            id="task-3",
            title="Active task",
            status="in_progress",
            priority="medium",
            assignee_id=None,
        ),
    ]

    with patch("workmesh.mcp_tools.tools.require_project_member"):
        with patch("workmesh.mcp_tools.tools.list_tasks", return_value=tasks):
            out = mcp_tools.tool_get_open_tasks(db, project_id=PROJECT_ID, user_id=USER_ID, limit=1)

    assert len(out["open_tasks"]) == 1
    assert out["open_tasks"][0]["title"] == "Open task"


def test_mcp_recent_updates_requires_project_membership():
    db = MagicMock()

    with patch(
        "workmesh.mcp_tools.tools.require_project_member",
        side_effect=HTTPException(status_code=404, detail="Project not found."),
    ):
        with pytest.raises(HTTPException) as exc:
            mcp_tools.tool_get_recent_updates(db, project_id=PROJECT_ID, user_id=USER_ID)

    assert exc.value.status_code == 404
