"""
Task Manager Tool
──────────────────
Manages a personal to-do list: add, complete, list, and delete tasks.
Persisted to a JSON file so tasks survive restarts.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from app.config import DATA_DIR
from app.tools.registry import registry

TASKS_FILE = DATA_DIR / "tasks.json"


def _load_tasks() -> dict[str, list[dict]]:
    if TASKS_FILE.exists():
        try:
            return json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_tasks(data: dict[str, list[dict]]) -> None:
    TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TASKS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


@registry.register(
    name="task_manager",
    description=(
        "Manage personal tasks/to-dos. Supported actions: "
        "'add' (create a task), 'list' (show all tasks), "
        "'complete' (mark a task done), 'delete' (remove a task). "
        "Each task has a title, optional priority (high/medium/low), and optional due_date."
    ),
    parameters={
        "action": "'add', 'list', 'complete', or 'delete'",
        "session_id": "User's session ID to scope tasks per user",
        "title": "(for add) The task title/description",
        "priority": "(for add, optional) 'high', 'medium', or 'low'. Default: 'medium'",
        "due_date": "(for add, optional) Due date string, e.g. '2026-02-20'",
        "task_id": "(for complete/delete) The ID of the task to update",
    },
)
def task_manager(
    action: str,
    session_id: str = "default",
    title: str = "",
    priority: str = "medium",
    due_date: str = "",
    task_id: str = "",
) -> str:
    data = _load_tasks()
    tasks = data.get(session_id, [])

    if action == "add":
        if not title:
            return "Error: task title is required for 'add' action."
        task = {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "priority": priority,
            "due_date": due_date or None,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
        }
        tasks.append(task)
        data[session_id] = tasks
        _save_tasks(data)
        return f"Task added: '{title}' (priority: {priority}, due: {due_date or 'none'}) [id: {task['id']}]"

    elif action == "list":
        if not tasks:
            return "You have no tasks. Use 'add' to create one."
        lines = []
        pending = [t for t in tasks if t["status"] == "pending"]
        done = [t for t in tasks if t["status"] == "done"]
        if pending:
            lines.append(f"📋 PENDING ({len(pending)}):")
            for t in pending:
                due = f" | due: {t['due_date']}" if t.get("due_date") else ""
                lines.append(f"  [{t['id']}] {t['title']} (priority: {t['priority']}{due})")
        if done:
            lines.append(f"\n✅ COMPLETED ({len(done)}):")
            for t in done:
                lines.append(f"  [{t['id']}] {t['title']}")
        return "\n".join(lines)

    elif action == "complete":
        for t in tasks:
            if t["id"] == task_id:
                t["status"] = "done"
                data[session_id] = tasks
                _save_tasks(data)
                return f"Task '{t['title']}' marked as complete."
        return f"Task with id '{task_id}' not found."

    elif action == "delete":
        original_len = len(tasks)
        tasks = [t for t in tasks if t["id"] != task_id]
        if len(tasks) < original_len:
            data[session_id] = tasks
            _save_tasks(data)
            return f"Task '{task_id}' deleted."
        return f"Task with id '{task_id}' not found."

    return f"Unknown action: '{action}'. Use 'add', 'list', 'complete', or 'delete'."
