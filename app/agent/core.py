"""
Agent Core
───────────
The central reasoning loop that implements the Reason → Plan → Act pattern.

Flow:
  1. Build a prompt with: persona system prompt + tool descriptions + memory + user message.
  2. Send to Groq (LLaMA 3.3 70B) and parse the structured response.
  3. If the LLM decides to call a tool → execute it → feed result back → loop.
  4. If the LLM provides a final answer → return it.
  5. Repeat up to MAX_REASONING_STEPS.

The agent is deliberately simple and explainable:
  - No frameworks (no LangChain, no CrewAI).
  - Pure prompt engineering + a parse-and-dispatch loop.
  - Every step is recorded in the reasoning trace.
"""

from __future__ import annotations

import json
import logging

from openai import OpenAI

from app.config import GROQ_API_KEY, GROQ_BASE_URL, GROQ_MODEL, MAX_REASONING_STEPS
from app.memory.store import memory
from app.models.schemas import (
    AgentStep,
    PersonaConfig,
    ReasoningResult,
    StepType,
    ToolCall,
)
from app.tools.registry import registry

# ── Import tools so they self-register ─────────────────────────────────
import app.tools.task_manager  # noqa: F401
import app.tools.study_planner  # noqa: F401
import app.tools.note_taker  # noqa: F401
import app.tools.goal_tracker  # noqa: F401
import app.tools.calculator  # noqa: F401
import app.tools.datetime_tool  # noqa: F401
import app.tools.web_search  # noqa: F401

logger = logging.getLogger(__name__)

# ── Configure Groq client (OpenAI-compatible) ─────────────────────────
client = OpenAI(api_key=GROQ_API_KEY, base_url=GROQ_BASE_URL)


# ── Prompt builders ────────────────────────────────────────────────────

def _build_system_prompt(persona: PersonaConfig) -> str:
    """Compose the system-level instruction for the LLM."""
    tools_desc = json.dumps(registry.list_schemas(), indent=2)
    constraints = "\n".join(f"- {c}" for c in persona.constraints)

    return f"""{persona.system_prompt}

Your name is {persona.name}. Your tone is {persona.tone}.

Constraints:
{constraints}

You have access to these tools:
{tools_desc}

IMPORTANT INSTRUCTIONS FOR RESPONDING:
You must respond with a valid JSON object in one of two formats:

FORMAT 1 — If you need to use a tool:
{{
  "thought": "your reasoning about what to do",
  "needs_tool": true,
  "tool_calls": [
    {{
      "tool_name": "tool_name_here",
      "arguments": {{"param": "value"}},
      "rationale": "why this tool is needed"
    }}
  ],
  "final_answer": null
}}

FORMAT 2 — If you can answer directly:
{{
  "thought": "your reasoning",
  "needs_tool": false,
  "tool_calls": [],
  "final_answer": "Your actual answer to the user"
}}

Rules:
- Always respond with ONLY valid JSON, no markdown, no extra text.
- Use tools when you need real-time data, calculations, or web info.
- If you already have enough information, give the final answer directly.
- CRITICAL: If tool results are already provided in the conversation, do NOT call the same tool again. Use the results to formulate your final_answer.
- After a tool has been used and results are available, you MUST set needs_tool to false and provide a final_answer summarizing the results for the user.
- Wrap your reasoning in the "thought" field.
"""


def _build_messages(
    persona: PersonaConfig,
    user_message: str,
    session_id: str,
    tool_context: list[dict] | None = None,
) -> list[dict[str, str]]:
    """Build the message list for the OpenAI-compatible chat API."""
    messages: list[dict[str, str]] = []

    # System instructions
    messages.append({"role": "system", "content": _build_system_prompt(persona)})

    # Conversation history from memory
    history = memory.get_history(session_id, limit=10)
    for entry in history:
        role = "user" if entry.role == "user" else "assistant"
        messages.append({"role": role, "content": entry.content})

    # Current user message
    messages.append({"role": "user", "content": user_message})

    # Tool results from current reasoning chain — presented as a clear exchange
    if tool_context:
        tool_summary = "\n".join(
            f"- {ctx['tool']}: {ctx['result']}" for ctx in tool_context
        )
        # Show the assistant's earlier tool action
        messages.append({
            "role": "assistant",
            "content": json.dumps({
                "thought": "I used tools to help answer the user's request.",
                "needs_tool": True,
                "tool_calls": [{"tool_name": ctx["tool"], "arguments": {}, "rationale": "needed"} for ctx in tool_context],
                "final_answer": None,
            }),
        })
        # Show tool results as a follow-up user message
        messages.append({
            "role": "user",
            "content": (
                f"The tools have been executed. Here are the results:\n{tool_summary}\n\n"
                "Now provide your final_answer to the user based on these results. "
                "Do NOT call any more tools. Set needs_tool to false."
            ),
        })

    return messages


# ── Response parsing ───────────────────────────────────────────────────

def _parse_llm_response(raw_text: str) -> ReasoningResult:
    """Parse the LLM's JSON response into a ReasoningResult."""
    # Strip markdown code fences if present
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last lines (``` markers)
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines).strip()

    try:
        data = json.loads(text)
        return ReasoningResult(
            thought=data.get("thought", ""),
            needs_tool=data.get("needs_tool", False),
            tool_calls=[ToolCall(**tc) for tc in data.get("tool_calls", [])],
            final_answer=data.get("final_answer"),
        )
    except (json.JSONDecodeError, Exception) as exc:
        logger.warning("Failed to parse LLM response as JSON: %s", exc)
        # Treat the entire response as a direct answer
        return ReasoningResult(
            thought="(response was not structured JSON)",
            needs_tool=False,
            tool_calls=[],
            final_answer=raw_text.strip(),
        )


# ── Main agent function ───────────────────────────────────────────────

async def run_agent(
    user_message: str,
    session_id: str = "default",
    persona: PersonaConfig | None = None,
) -> tuple[str, list[AgentStep]]:
    """
    Execute the full agent loop for a user message.

    Returns:
        (final_reply, list_of_reasoning_steps)
    """
    from app.persona.manager import load_persona

    persona = persona or load_persona()
    steps: list[AgentStep] = []
    tool_context: list[dict] = []

    # Save user message to memory
    memory.add(session_id, "user", user_message)

    for step_num in range(MAX_REASONING_STEPS):
        logger.info("Agent step %d/%d", step_num + 1, MAX_REASONING_STEPS)

        # ── 1. Build messages and call Groq ────────────────────────────
        messages = _build_messages(persona, user_message, session_id, tool_context)

        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=messages,
                temperature=0.3,
                max_tokens=1024,
            )
            raw_text = response.choices[0].message.content
        except Exception as exc:
            logger.error("Groq API error: %s", exc)
            error_msg = f"I encountered an error communicating with the language model: {exc}"
            steps.append(AgentStep(step_type=StepType.RESPONSE, content=error_msg))
            return error_msg, steps

        # ── 2. Parse the reasoning ─────────────────────────────────────
        result = _parse_llm_response(raw_text)

        steps.append(AgentStep(
            step_type=StepType.REASONING,
            content=result.thought,
            data={"raw_response": raw_text[:500]},
        ))

        # ── 3. If no tool needed → return final answer ────────────────
        if not result.needs_tool or not result.tool_calls:
            final = result.final_answer or result.thought
            steps.append(AgentStep(step_type=StepType.RESPONSE, content=final))
            memory.add(session_id, "assistant", final)
            return final, steps

        # ── 4. Execute each tool call ──────────────────────────────────
        steps.append(AgentStep(
            step_type=StepType.PLAN,
            content=f"Planning to use {len(result.tool_calls)} tool(s)",
            data={"tools": [tc.tool_name for tc in result.tool_calls]},
        ))

        for tc in result.tool_calls:
            tool_spec = registry.get(tc.tool_name)
            if not tool_spec:
                error = f"Tool '{tc.tool_name}' not found in registry."
                steps.append(AgentStep(
                    step_type=StepType.TOOL_RESULT,
                    content=error,
                    data={"tool": tc.tool_name, "error": True},
                ))
                tool_context.append({"tool": tc.tool_name, "result": error})
                continue

            steps.append(AgentStep(
                step_type=StepType.TOOL_CALL,
                content=f"Calling {tc.tool_name}({tc.arguments})",
                data={"tool": tc.tool_name, "arguments": tc.arguments, "rationale": tc.rationale},
            ))

            try:
                tool_result = await tool_spec.execute(**tc.arguments)
            except Exception as exc:
                tool_result = f"Tool execution error: {exc}"

            steps.append(AgentStep(
                step_type=StepType.TOOL_RESULT,
                content=tool_result,
                data={"tool": tc.tool_name},
            ))

            tool_context.append({"tool": tc.tool_name, "result": tool_result})

        # Loop continues — the agent will reason again with tool results

    # ── Exhausted all steps ────────────────────────────────────────────
    fallback = "I've done my best reasoning but couldn't reach a complete answer. Here's what I found so far."
    if tool_context:
        fallback += "\n" + "\n".join(f"- {tc['tool']}: {tc['result']}" for tc in tool_context)
    steps.append(AgentStep(step_type=StepType.RESPONSE, content=fallback))
    memory.add(session_id, "assistant", fallback)
    return fallback, steps
