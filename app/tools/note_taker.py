"""
Note Taker Tool
────────────────
Stores, retrieves, and searches personal notes. Supports tagging for
easy retrieval. Acts as the agent's persistent knowledge notebook.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime

from app.config import DATA_DIR
from app.tools.registry import registry

NOTES_FILE = DATA_DIR / "notes.json"


def _load_notes() -> dict[str, list[dict]]:
    if NOTES_FILE.exists():
        try:
            return json.loads(NOTES_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, IOError):
            return {}
    return {}


def _save_notes(data: dict[str, list[dict]]) -> None:
    NOTES_FILE.parent.mkdir(parents=True, exist_ok=True)
    NOTES_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


@registry.register(
    name="note_taker",
    description=(
        "Store and retrieve personal notes. Actions: "
        "'save' (save a note with optional tags), "
        "'list' (show all notes), "
        "'search' (find notes by keyword or tag), "
        "'delete' (remove a note by ID). "
        "Use this for summarizing learnings, saving key concepts, or bookmarking ideas."
    ),
    parameters={
        "action": "'save', 'list', 'search', or 'delete'",
        "session_id": "User's session ID",
        "content": "(for save) The note content text",
        "tags": "(for save, optional) Comma-separated tags, e.g. 'ml,python,important'",
        "query": "(for search) Keyword or tag to search for",
        "note_id": "(for delete) The ID of the note to delete",
    },
)
def note_taker(
    action: str,
    session_id: str = "default",
    content: str = "",
    tags: str = "",
    query: str = "",
    note_id: str = "",
) -> str:
    data = _load_notes()
    notes = data.get(session_id, [])

    if action == "save":
        if not content:
            return "Error: note content is required."
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        note = {
            "id": uuid.uuid4().hex[:8],
            "content": content,
            "tags": tag_list,
            "created_at": datetime.utcnow().isoformat(),
        }
        notes.append(note)
        data[session_id] = notes
        _save_notes(data)
        tag_str = f" [tags: {', '.join(tag_list)}]" if tag_list else ""
        return f"Note saved{tag_str} [id: {note['id']}]"

    elif action == "list":
        if not notes:
            return "No notes saved yet. Use 'save' to create one."
        lines = [f"📝 YOUR NOTES ({len(notes)}):"]
        for n in notes[-20:]:  # Show last 20
            tag_str = f" [{', '.join(n['tags'])}]" if n.get("tags") else ""
            preview = n["content"][:80] + ("..." if len(n["content"]) > 80 else "")
            lines.append(f"  [{n['id']}]{tag_str} {preview}")
        return "\n".join(lines)

    elif action == "search":
        if not query:
            return "Error: search query is required."
        q = query.lower()
        results = [
            n for n in notes
            if q in n["content"].lower() or q in [t.lower() for t in n.get("tags", [])]
        ]
        if not results:
            return f"No notes matching '{query}'."
        lines = [f"🔍 FOUND {len(results)} note(s) for '{query}':"]
        for n in results:
            tag_str = f" [{', '.join(n['tags'])}]" if n.get("tags") else ""
            preview = n["content"][:100] + ("..." if len(n["content"]) > 100 else "")
            lines.append(f"  [{n['id']}]{tag_str} {preview}")
        return "\n".join(lines)

    elif action == "delete":
        original_len = len(notes)
        notes = [n for n in notes if n["id"] != note_id]
        if len(notes) < original_len:
            data[session_id] = notes
            _save_notes(data)
            return f"Note '{note_id}' deleted."
        return f"Note with id '{note_id}' not found."

    return f"Unknown action: '{action}'. Use 'save', 'list', 'search', or 'delete'."
