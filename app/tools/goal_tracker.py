"""
Goal Tracker Tool
──────────────────
Track personal learning and productivity goals with progress updates.
Helps the user set targets and monitor their advancement.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from app.config import DATA_DIR
from app.tools.registry import registry

GOALS_FILE = DATA_DIR / "goals.json"


def _load_goals() -> dict[str, list[dict]]:
    if GOALS_FILE.exists():
        try:
            return json.loads(GOALS_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_goals(data: dict[str, list[dict]]) -> None:
    GOALS_FILE.parent.mkdir(parents=True, exist_ok=True)
    GOALS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


@registry.register(
    name="goal_tracker",
    description=(
        "Track personal learning and productivity goals. Actions: "
        "'set' (create a new goal with a target), "
        "'progress' (update progress on a goal), "
        "'list' (show all goals with progress), "
        "'delete' (remove a goal). "
        "Use this for tracking things like 'Complete Python course' or 'Read 5 papers this month'."
    ),
    parameters={
        "action": "'set', 'progress', 'list', or 'delete'",
        "session_id": "User's session ID",
        "title": "(for set) Goal title",
        "target": "(for set) Target description or number, e.g. '5 chapters' or '100%'",
        "deadline": "(for set, optional) Deadline date string, e.g. '2026-03-01'",
        "goal_id": "(for progress/delete) The ID of the goal",
        "update": "(for progress) Progress update text, e.g. 'Finished chapter 3'",
        "percent": "(for progress, optional) Completion percentage 0-100",
    },
)
def goal_tracker(
    action: str,
    session_id: str = "default",
    title: str = "",
    target: str = "",
    deadline: str = "",
    goal_id: str = "",
    update: str = "",
    percent: int = 0,
) -> str:
    data = _load_goals()
    goals = data.get(session_id, [])

    if action == "set":
        if not title:
            return "Error: goal title is required."
        goal = {
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "target": target or "Complete",
            "deadline": deadline or None,
            "percent": 0,
            "updates": [],
            "status": "active",
            "created_at": datetime.utcnow().isoformat(),
        }
        goals.append(goal)
        data[session_id] = goals
        _save_goals(data)
        dl = f" by {deadline}" if deadline else ""
        return f"Goal set: '{title}' — target: {goal['target']}{dl} [id: {goal['id']}]"

    elif action == "list":
        if not goals:
            return "No goals set. Use 'set' to create one."
        active = [g for g in goals if g["status"] == "active"]
        achieved = [g for g in goals if g["status"] == "achieved"]
        lines = []
        if active:
            lines.append(f"🎯 ACTIVE GOALS ({len(active)}):")
            for g in active:
                bar_len = 20
                filled = int(bar_len * g["percent"] / 100)
                bar = "█" * filled + "░" * (bar_len - filled)
                dl = f" | deadline: {g['deadline']}" if g.get("deadline") else ""
                lines.append(f"  [{g['id']}] {g['title']}")
                lines.append(f"         [{bar}] {g['percent']}%{dl}")
                if g.get("updates"):
                    latest = g["updates"][-1]
                    lines.append(f"         Last update: {latest['text']}")
        if achieved:
            lines.append(f"\n🏆 ACHIEVED ({len(achieved)}):")
            for g in achieved:
                lines.append(f"  [{g['id']}] {g['title']}")
        return "\n".join(lines)

    elif action == "progress":
        for g in goals:
            if g["id"] == goal_id:
                if update:
                    g["updates"].append({
                        "text": update,
                        "timestamp": datetime.utcnow().isoformat(),
                    })
                if percent:
                    g["percent"] = min(100, max(0, int(percent)))
                if g["percent"] >= 100:
                    g["status"] = "achieved"
                    data[session_id] = goals
                    _save_goals(data)
                    return f"🏆 Congratulations! Goal '{g['title']}' achieved!"
                data[session_id] = goals
                _save_goals(data)
                return f"Goal '{g['title']}' updated — now at {g['percent']}%. {update}"
        return f"Goal with id '{goal_id}' not found."

    elif action == "delete":
        original_len = len(goals)
        goals = [g for g in goals if g["id"] != goal_id]
        if len(goals) < original_len:
            data[session_id] = goals
            _save_goals(data)
            return f"Goal '{goal_id}' deleted."
        return f"Goal with id '{goal_id}' not found."

    return f"Unknown action: '{action}'. Use 'set', 'progress', 'list', or 'delete'."
