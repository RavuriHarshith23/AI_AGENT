"""
Study Planner Tool
───────────────────
Helps create and manage study schedules. Users can add study sessions,
view their weekly plan, and track study hours by subject.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from app.config import DATA_DIR
from app.tools.registry import registry

STUDY_FILE = DATA_DIR / "study_plan.json"


def _load_plans() -> dict[str, list[dict]]:
    if STUDY_FILE.exists():
        try:
            return json.loads(STUDY_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_plans(data: dict[str, list[dict]]) -> None:
    STUDY_FILE.parent.mkdir(parents=True, exist_ok=True)
    STUDY_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


@registry.register(
    name="study_planner",
    description=(
        "Manage study sessions and schedules. Actions: "
        "'add' (schedule a study session), 'list' (view all planned sessions), "
        "'summary' (hours per subject), 'complete' (mark a session as done), "
        "'suggest' (get a study plan suggestion based on subjects and available hours)."
    ),
    parameters={
        "action": "'add', 'list', 'summary', 'complete', or 'suggest'",
        "session_id": "User's session ID",
        "subject": "(for add) Subject name, e.g. 'Machine Learning'",
        "date": "(for add) Date of session, e.g. '2026-02-20'",
        "duration_hours": "(for add) Duration in hours, e.g. 2",
        "topic": "(for add, optional) Specific topic within the subject",
        "entry_id": "(for complete) ID of the study session to mark done",
        "subjects": "(for suggest) Comma-separated subjects, e.g. 'Math,Physics,AI'",
        "hours_per_day": "(for suggest) Available study hours per day",
    },
)
def study_planner(
    action: str,
    session_id: str = "default",
    subject: str = "",
    date: str = "",
    duration_hours: float = 1.0,
    topic: str = "",
    entry_id: str = "",
    subjects: str = "",
    hours_per_day: float = 4.0,
) -> str:
    data = _load_plans()
    plan = data.get(session_id, [])

    if action == "add":
        if not subject or not date:
            return "Error: 'subject' and 'date' are required for adding a study session."
        entry = {
            "id": uuid.uuid4().hex[:8],
            "subject": subject,
            "topic": topic or "General",
            "date": date,
            "duration_hours": duration_hours,
            "status": "planned",
            "created_at": datetime.utcnow().isoformat(),
        }
        plan.append(entry)
        data[session_id] = plan
        _save_plans(data)
        return (
            f"Study session added: {subject} — '{topic or 'General'}' "
            f"on {date} for {duration_hours}h [id: {entry['id']}]"
        )

    elif action == "list":
        if not plan:
            return "No study sessions scheduled. Use 'add' to create one."
        planned = [s for s in plan if s["status"] == "planned"]
        done = [s for s in plan if s["status"] == "done"]
        lines = []
        if planned:
            lines.append(f"📚 PLANNED SESSIONS ({len(planned)}):")
            for s in sorted(planned, key=lambda x: x["date"]):
                lines.append(
                    f"  [{s['id']}] {s['date']} | {s['subject']}: {s['topic']} ({s['duration_hours']}h)"
                )
        if done:
            lines.append(f"\n✅ COMPLETED ({len(done)}):")
            for s in done:
                lines.append(f"  [{s['id']}] {s['subject']}: {s['topic']} ({s['duration_hours']}h)")
        return "\n".join(lines)

    elif action == "summary":
        if not plan:
            return "No study data yet."
        subject_hours: dict[str, dict[str, float]] = {}
        for s in plan:
            subj = s["subject"]
            if subj not in subject_hours:
                subject_hours[subj] = {"planned": 0, "completed": 0}
            if s["status"] == "done":
                subject_hours[subj]["completed"] += s["duration_hours"]
            else:
                subject_hours[subj]["planned"] += s["duration_hours"]
        lines = ["📊 STUDY HOURS BY SUBJECT:"]
        total_planned = 0
        total_done = 0
        for subj, hours in subject_hours.items():
            lines.append(f"  {subj}: {hours['completed']}h done / {hours['planned']}h planned")
            total_planned += hours["planned"]
            total_done += hours["completed"]
        lines.append(f"\n  TOTAL: {total_done}h completed / {total_planned}h remaining")
        return "\n".join(lines)

    elif action == "complete":
        for s in plan:
            if s["id"] == entry_id:
                s["status"] = "done"
                data[session_id] = plan
                _save_plans(data)
                return f"Study session '{s['subject']}: {s['topic']}' marked as complete."
        return f"Session with id '{entry_id}' not found."

    elif action == "suggest":
        subj_list = [s.strip() for s in subjects.split(",") if s.strip()]
        if not subj_list:
            return "Error: provide subjects as comma-separated list, e.g. 'Math,Physics,AI'."
        hours = float(hours_per_day)
        per_subject = round(hours / len(subj_list), 1)
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        lines = [f"📅 SUGGESTED WEEKLY STUDY PLAN ({hours}h/day):"]
        for i, day in enumerate(days):
            # Rotate subjects across days for variety
            day_subjects = subj_list[i % len(subj_list) : i % len(subj_list) + 2]
            if len(day_subjects) < 2 and len(subj_list) > 1:
                day_subjects.append(subj_list[(i + 1) % len(subj_list)])
            time_each = round(hours / len(day_subjects), 1)
            sessions = ", ".join(f"{s} ({time_each}h)" for s in day_subjects)
            lines.append(f"  {day}: {sessions}")
        lines.append(f"\nTip: Focus on weaker subjects during peak energy hours.")
        return "\n".join(lines)

    return f"Unknown action: '{action}'. Use 'add', 'list', 'summary', 'complete', or 'suggest'."
