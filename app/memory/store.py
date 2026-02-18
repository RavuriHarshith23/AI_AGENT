"""
Memory Store
─────────────
Persistent, session-scoped conversation memory backed by a JSON file.
Keeps the agent's conversation history so it can reference prior turns.
Decoupled from the agent — the agent just calls add() and get_history().
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

from app.config import MAX_MEMORY_ITEMS, MEMORY_FILE
from app.models.schemas import MemoryEntry


class MemoryStore:
    """
    Simple file-backed memory store.
    Organises entries by session_id for multi-session support.
    """

    def __init__(self, filepath: Path | None = None) -> None:
        self._filepath = filepath or MEMORY_FILE
        self._data: dict[str, list[dict]] = {}
        self._load()

    # ── persistence ────────────────────────────────────────────────────

    def _load(self) -> None:
        if self._filepath.exists():
            try:
                raw = json.loads(self._filepath.read_text(encoding="utf-8"))
                self._data = raw if isinstance(raw, dict) else {}
            except (json.JSONDecodeError, IOError):
                self._data = {}

    def _save(self) -> None:
        self._filepath.parent.mkdir(parents=True, exist_ok=True)
        self._filepath.write_text(
            json.dumps(self._data, indent=2, default=str),
            encoding="utf-8",
        )

    # ── public API ─────────────────────────────────────────────────────

    def add(self, session_id: str, role: str, content: str, **metadata: object) -> MemoryEntry:
        """Append a memory entry to a session."""
        entry = MemoryEntry(
            id=uuid.uuid4().hex[:12],
            timestamp=datetime.utcnow().isoformat(),
            role=role,
            content=content,
            metadata=dict(metadata),
        )
        if session_id not in self._data:
            self._data[session_id] = []

        self._data[session_id].append(entry.model_dump())

        # Trim old entries if over limit
        if len(self._data[session_id]) > MAX_MEMORY_ITEMS:
            self._data[session_id] = self._data[session_id][-MAX_MEMORY_ITEMS:]

        self._save()
        return entry

    def get_history(self, session_id: str, limit: int = 20) -> list[MemoryEntry]:
        """Retrieve recent memory entries for a session."""
        raw = self._data.get(session_id, [])
        entries = [MemoryEntry(**item) for item in raw[-limit:]]
        return entries

    def clear_session(self, session_id: str) -> None:
        """Delete all memory for a session."""
        self._data.pop(session_id, None)
        self._save()

    def list_sessions(self) -> list[str]:
        """Return all session IDs with stored memory."""
        return list(self._data.keys())


# ── Global instance ────────────────────────────────────────────────────
memory = MemoryStore()
