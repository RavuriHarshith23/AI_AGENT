"""
Persona Manager
───────────────
Loads persona configurations from JSON files in the /personas directory.
Personas define the agent's name, tone, constraints, and system prompt.
Completely decoupled from the agent core — the agent just receives a PersonaConfig.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.config import DEFAULT_PERSONA, PERSONAS_DIR
from app.models.schemas import PersonaConfig


def load_persona(name: str | None = None) -> PersonaConfig:
    """
    Load a persona by name from the personas/ directory.
    Falls back to the default persona, then to a hardcoded baseline.
    """
    persona_name = name or DEFAULT_PERSONA
    persona_file = PERSONAS_DIR / f"{persona_name}.json"

    if persona_file.exists():
        data = json.loads(persona_file.read_text(encoding="utf-8"))
        return PersonaConfig(**data)

    # If the requested persona doesn't exist, try the default
    default_file = PERSONAS_DIR / f"{DEFAULT_PERSONA}.json"
    if default_file.exists():
        data = json.loads(default_file.read_text(encoding="utf-8"))
        return PersonaConfig(**data)

    # Hardcoded fallback — always works
    return PersonaConfig(
        name="Agent",
        description="A helpful AI assistant.",
        system_prompt=(
            "You are a helpful, concise AI assistant. "
            "Answer clearly and accurately."
        ),
        tone="professional",
        constraints=["Be factual", "Cite sources when possible"],
    )


def list_personas() -> list[str]:
    """Return names of all available persona files."""
    if not PERSONAS_DIR.exists():
        return [DEFAULT_PERSONA]
    return [p.stem for p in PERSONAS_DIR.glob("*.json")]
