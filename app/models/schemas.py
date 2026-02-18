"""
Pydantic models for request/response validation and internal data structures.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────

class StepType(str, Enum):
    REASONING = "reasoning"
    PLAN = "plan"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    RESPONSE = "response"


# ── Agent internals ────────────────────────────────────────────────────

class AgentStep(BaseModel):
    """A single step in the agent's reasoning trace."""
    step_type: StepType
    content: str
    data: dict[str, Any] = Field(default_factory=dict)


class ToolCall(BaseModel):
    """Represents a planned tool invocation."""
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    rationale: str = ""


class ReasoningResult(BaseModel):
    """Output of the reasoning engine."""
    thought: str
    needs_tool: bool = False
    tool_calls: list[ToolCall] = Field(default_factory=list)
    final_answer: str | None = None


# ── Persona ────────────────────────────────────────────────────────────

class PersonaConfig(BaseModel):
    """Defines the agent's personality and behavioral rules."""
    name: str = "Agent"
    description: str = "A helpful AI assistant."
    system_prompt: str = "You are a helpful assistant."
    tone: str = "professional"
    constraints: list[str] = Field(default_factory=list)


# ── Memory ─────────────────────────────────────────────────────────────

class MemoryEntry(BaseModel):
    """A single memory record."""
    id: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    role: str  # "user" | "assistant" | "system"
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


# ── API schemas ────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Incoming request from the API consumer."""
    message: str
    session_id: str = "default"
    persona: str | None = None  # override persona name


class ChatResponse(BaseModel):
    """Response returned to the API consumer."""
    reply: str
    session_id: str
    steps: list[AgentStep] = Field(default_factory=list)
    persona: str = ""


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
