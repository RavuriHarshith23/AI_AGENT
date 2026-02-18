"""
FastAPI Application
────────────────────
Exposes the agent through REST endpoints.

Endpoints:
  POST /chat          — Send a message, get an agent response
  GET  /health        — Health check
  GET  /personas      — List available personas
  GET  /sessions      — List sessions with stored memory
  DELETE /memory/{id} — Clear memory for a session
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.agent.core import run_agent
from app.memory.store import memory
from app.models.schemas import ChatRequest, ChatResponse, HealthResponse
from app.persona.manager import list_personas, load_persona

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(name)-20s │ %(levelname)-7s │ %(message)s",
)
logger = logging.getLogger(__name__)

# ── App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Autonomous Personal Productivity & Learning Assistant",
    description="An agentic AI backend that helps manage tasks, study plans, notes, and goals — with autonomous reasoning, tool use, persona, and memory.",
    version="1.0.0",
)

# CORS — allow all origins for development; tighten for production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Endpoints ──────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return HealthResponse()


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main conversation endpoint.
    Sends the user message through the agent loop and returns the reply
    along with the full reasoning trace.
    """
    logger.info(
        "Chat request | session=%s persona=%s msg=%s",
        request.session_id,
        request.persona or "default",
        request.message[:80],
    )

    # Load persona
    persona = load_persona(request.persona)

    try:
        reply, steps = await run_agent(
            user_message=request.message,
            session_id=request.session_id,
            persona=persona,
        )
    except Exception as exc:
        logger.exception("Agent error")
        raise HTTPException(status_code=500, detail=str(exc))

    return ChatResponse(
        reply=reply,
        session_id=request.session_id,
        steps=steps,
        persona=persona.name,
    )


@app.get("/personas")
async def get_personas():
    """List all available persona configurations."""
    names = list_personas()
    personas = []
    for name in names:
        p = load_persona(name)
        personas.append({
            "name": p.name,
            "description": p.description,
            "tone": p.tone,
        })
    return {"personas": personas}


@app.get("/sessions")
async def get_sessions():
    """List all session IDs with stored conversation memory."""
    return {"sessions": memory.list_sessions()}


@app.delete("/memory/{session_id}")
async def clear_memory(session_id: str):
    """Clear all memory for a specific session."""
    memory.clear_session(session_id)
    return {"status": "cleared", "session_id": session_id}
