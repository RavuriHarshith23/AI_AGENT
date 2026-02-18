"""
Configuration management.
Loads settings from environment variables with sensible defaults.
"""

import os
from pathlib import Path

# ── Paths ──────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PERSONAS_DIR = BASE_DIR / "personas"

# Ensure data directory exists
DATA_DIR.mkdir(exist_ok=True)

# ── LLM Settings (Groq) ───────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

# ── Agent Settings ────────────────────────────────────────────────────
MAX_REASONING_STEPS = int(os.getenv("MAX_REASONING_STEPS", "5"))
DEFAULT_PERSONA = os.getenv("DEFAULT_PERSONA", "default")

# ── Memory Settings ───────────────────────────────────────────────────
MEMORY_FILE = DATA_DIR / "memory.json"
MAX_MEMORY_ITEMS = int(os.getenv("MAX_MEMORY_ITEMS", "200"))
