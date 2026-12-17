"""Read-only MCP tool implementations (reuse backend services)."""

from __future__ import annotations

from uuid import UUID

from workmesh.core.authorization import require_project_member
from workmesh.dashboard import service as dashboard_service
from workmesh.tasks.service import list_tasks
from workmesh.updates.service import list_task_updates


def tool_get_project_status(db, *, project_id: str, user_id: str) -> dict:
    pid = UUID(project_id)
    uid = UUID(user_id)
    data = dashboard_service.get_dashboard(db, project_id=pid, actor_id=uid)
    return {
        "project": data["project"],
        "task_summary": data["task_summary"],
        "blocked_tasks_count": len(data["blocked_tasks"]),
        "recent_activity_count": len(data["recent_activity"]),
    }


def tool_get_open_tasks(db, *, project_id: str, user_id: str, limit: int = 50) -> dict:
    pid = UUID(project_id)
    uid = UUID(user_id)
    require_project_member(db, project_id=pid, user_id=uid)

    items = list_tasks(
        db,
        project_id=pid,
        actor_id=uid,
        status=None,
        priority=None,
        assignee_id=None,
        mine=False,
        limit=100,
        offset=0,
    )

    open_tasks = [
        {
            "id": str(task.id),
            "title": task.title,
            "status": task.status,
            "priority": task.priority,
            "assignee_id": str(task.assignee_id) if task.assignee_id else None,
        }
        for task in items
        if task.status in ("todo", "in_progress", "blocked")
    ]

    return {"project_id": project_id, "open_tasks": open_tasks[:limit]}


def tool_get_recent_updates(db, *, project_id: str, user_id: str, limit: int = 20) -> dict:
    pid = UUID(project_id)
    uid = UUID(user_id)
    require_project_member(db, project_id=pid, user_id=uid)

    tasks = list_tasks(
        db,
        project_id=pid,
        actor_id=uid,
        status=None,
        priority=None,
        assignee_id=None,
        mine=False,
        limit=100,
        offset=0,
    )

    out = []
    for task in tasks:
        updates = list_task_updates(
            db,
            task_id=task.id,
            actor_id=uid,
            limit=5,
            offset=0,
        )
        for update in updates:
            out.append(
                {
                    "update_id": str(update["id"]),
                    "task_id": str(update["task_id"]),
                    "created_at": update["created_at"],
                    "status": update["status"],
                    "priority": update["priority"],
                    "blocker": update["blocker"],
                }
            )

    out.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return {"project_id": project_id, "recent_updates": out[:limit]}
