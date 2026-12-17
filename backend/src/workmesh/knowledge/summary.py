
"""Authorized, database-backed project summaries."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from workmesh.core.authorization import require_project_member
from workmesh.projects.models import Project
from workmesh.tasks.models import Task
from workmesh.updates.models import WorkUpdate


def get_project_summary(
    db: Session,
    *,
    project_id: UUID,
    actor_id: UUID,
    recent_limit: int = 10,
) -> dict[str, Any]:
    """Return exact project statistics and bounded recent activity."""

    require_project_member(
        db,
        project_id=project_id,
        user_id=actor_id,
    )

    project = db.scalar(
        select(Project).where(Project.id == project_id)
    )

    if project is None:
        return {"project_id": str(project_id), "available": False}

    recent_limit = max(1, min(recent_limit, 50))

    task_total = db.scalar(
        select(func.count())
        .select_from(Task)
        .where(Task.project_id == project_id)
    ) or 0

    task_statuses = db.execute(
        select(Task.status, func.count())
        .where(Task.project_id == project_id)
        .group_by(Task.status)
    ).all()

    task_priorities = db.execute(
        select(Task.priority, func.count())
        .where(Task.project_id == project_id)
        .group_by(Task.priority)
    ).all()

    update_total = db.scalar(
        select(func.count())
        .select_from(WorkUpdate)
        .where(WorkUpdate.project_id == project_id)
    ) or 0

    update_statuses = db.execute(
        select(WorkUpdate.status, func.count())
        .where(WorkUpdate.project_id == project_id)
        .group_by(WorkUpdate.status)
    ).all()

    update_priorities = db.execute(
        select(WorkUpdate.priority, func.count())
        .where(WorkUpdate.project_id == project_id)
        .group_by(WorkUpdate.priority)
    ).all()

    blocker_total = db.scalar(
        select(func.count())
        .select_from(WorkUpdate)
        .where(
            WorkUpdate.project_id == project_id,
            func.length(func.trim(WorkUpdate.blocker)) > 0,
        )
    ) or 0

    recent_updates = db.execute(
        select(
            WorkUpdate.id,
            WorkUpdate.task_id,
            Task.title.label("task_title"),
            WorkUpdate.status,
            WorkUpdate.priority,
            WorkUpdate.blocker,
            WorkUpdate.next_step,
            WorkUpdate.completed_work,
            WorkUpdate.current_work,
            WorkUpdate.created_at,
        )
        .join(Task, Task.id == WorkUpdate.task_id)
        .where(WorkUpdate.project_id == project_id)
        .order_by(WorkUpdate.created_at.desc())
        .limit(recent_limit)
    ).mappings().all()

    recent_tasks = db.execute(
        select(
            Task.id,
            Task.title,
            Task.status,
            Task.priority,
            Task.assignee_id,
            Task.created_at,
            Task.updated_at,
        )
        .where(Task.project_id == project_id)
        .order_by(Task.updated_at.desc())
        .limit(recent_limit)
    ).mappings().all()

    return {
        "available": True,
        "project": {
            "id": str(project.id),
            "name": project.name,
            "description": project.description,
            "created_at": project.created_at.isoformat(),
            "updated_at": project.updated_at.isoformat(),
        },
        "task_statistics": {
            "total": task_total,
            "by_status": dict(task_statuses),
            "by_priority": dict(task_priorities),
        },
        "work_update_statistics": {
            "total": update_total,
            "by_status": dict(update_statuses),
            "by_priority": dict(update_priorities),
            "blocker_reports": blocker_total,
        },
        "recent_tasks": [
            {
                **dict(task),
                "id": str(task["id"]),
                "assignee_id": (
                    str(task["assignee_id"])
                    if task["assignee_id"] is not None
                    else None
                ),
                "created_at": (
                    task["created_at"].isoformat()
                    if task["created_at"]
                    else None
                ),
                "updated_at": (
                    task["updated_at"].isoformat()
                    if task["updated_at"]
                    else None
                ),
            }
            for task in recent_tasks
        ],
        "recent_updates": [
            {
                **dict(update),
                "id": str(update["id"]),
                "task_id": str(update["task_id"]),
                "created_at": (
                    update["created_at"].isoformat()
                    if update["created_at"]
                    else None
                ),
            }
            for update in recent_updates
        ],
    }


def format_database_fallback(
    summary: dict[str, Any],
) -> dict[str, Any]:
    """Format a useful project overview without calling an AI provider."""

    if not summary.get("available"):
        return {
            "answer": "I couldn't find this project.",
            "citations": [],
            "grounded": False,
            "ai_fallback": True,
            "error_type": "project_unavailable",
        }

    project = summary["project"]
    tasks = summary["task_statistics"]
    updates = summary["work_update_statistics"]

    task_statuses = tasks["by_status"]
    task_priorities = tasks["by_priority"]

    lines = [
        f"# {project['name']} — Project Overview",
        "",
        "Gemini is currently unavailable, so here's a database-backed "
        "overview using exact project statistics. No AI-generated guesses.",
        "",
        "## Task Progress",
        f"- **Total tasks:** {tasks['total']}",
    ]

    if task_statuses:
        lines.append("- **By status:**")
        for status, count in sorted(task_statuses.items()):
            lines.append(f"  - {status}: {count}")

    if task_priorities:
        lines.append("- **By priority:**")
        for priority, count in sorted(task_priorities.items()):
            lines.append(f"  - {priority}: {count}")

    lines.extend([
        "",
        "## Work Updates",
        f"- **Total updates:** {updates['total']}",
        f"- **Blocker reports:** {updates['blocker_reports']}",
    ])

    if updates["by_status"]:
        lines.append("- **Update status breakdown:**")
        for status, count in sorted(updates["by_status"].items()):
            lines.append(f"  - {status}: {count}")

    if updates["by_priority"]:
        lines.append("- **Update priority breakdown:**")
        for priority, count in sorted(updates["by_priority"].items()):
            lines.append(f"  - {priority}: {count}")

    citations = []
    recent_tasks = summary.get("recent_tasks", [])
    recent_updates = summary.get("recent_updates", [])

    if recent_tasks:
        lines.extend(["", "## Recently Updated Tasks"])
        for index, task in enumerate(recent_tasks[:10], start=1):
            lines.append(
                f"- **{task['title']}** — "
                f"{task['status']}, priority {task['priority']} "
                f"[T{index}]"
            )
            citations.append({
                "index": f"T{index}",
                "source_type": "task",
                "source_id": task["id"],
                "title": task["title"],
                "created_at": task.get("updated_at"),
            })

    if recent_updates:
        lines.extend(["", "## Recent Work Updates"])
        for index, update in enumerate(recent_updates[:10], start=1):
            title = update.get("task_title") or "Project task"
            update_text = (
                update.get("current_work")
                or update.get("completed_work")
                or "Update submitted"
            )
            lines.append(
                f"- **{title}** ? {update_text} [U{index}]"
            )
            citations.append({
                "index": f"U{index}",
                "source_type": "work_update",
                "source_id": update["id"],
                "title": title,
                "created_at": update.get("created_at"),
            })

    return {
        "answer": "\n".join(lines),
        "citations": citations,
        "grounded": True,
        "project_id": project["id"],
        "ai_fallback": True,
        "error_type": "ai_unavailable",
        "fallback_source": "postgresql",
    }
