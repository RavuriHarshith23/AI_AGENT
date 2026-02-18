# Autonomous Personal Productivity & Learning Assistant

An **agentic AI system** built with Python and FastAPI, powered by **Google Gemini**.

This is an autonomous assistant that helps users manage tasks, plan study sessions, take notes, track learning goals, and improve personal productivity — all through natural conversation. The agent reasons about what tools to use, executes them, and responds with actionable results.

---

## Architecture

```
User Message
     │
     ▼
┌─────────────────────────────────────────────┐
│  FastAPI  (/chat endpoint)                  │
├─────────────────────────────────────────────┤
│  Persona Manager   │   Memory Store         │
│  (loads behavior)  │   (session history)     │
├─────────────────────────────────────────────┤
│              Agent Core Loop                │
│  ┌────────┐  ┌────────┐  ┌───────────────┐ │
│  │ REASON │→ │  PLAN  │→ │  ACT (tools)  │ │
│  └────────┘  └────────┘  └───────────────┘ │
│       ▲                         │           │
│       └─────────────────────────┘           │
│            (loop until answer)              │
├─────────────────────────────────────────────┤
│  Productivity Tool Suite                    │
│  ├── task_manager    (to-do lists)          │
│  ├── study_planner   (study scheduling)     │
│  ├── note_taker      (save & search notes)  │
│  ├── goal_tracker    (goals & progress)     │
│  ├── calculator      (math)                 │
│  ├── datetime        (dates & time)         │
│  └── web_search      (web lookup)           │
└─────────────────────────────────────────────┘
```

### Agent Loop (Reason → Plan → Act)

1. **Reason** — The LLM analyzes the user query, conversation history, and any tool results.
2. **Plan** — It decides whether a tool is needed, and which one(s) to call.
3. **Act** — The selected tool is executed; the result is fed back into the next reasoning step.
4. **Respond** — When sufficient information is gathered, the agent produces a final answer.

Every step is captured in a reasoning trace returned with the API response.

---

## Project Structure

```
AI_PERSONA_AGENT/
├── app/
│   ├── config.py              # Environment-based configuration
│   ├── main.py                # FastAPI application & endpoints
│   ├── agent/
│   │   └── core.py            # Agent reasoning loop (the brain)
│   ├── memory/
│   │   └── store.py           # JSON-backed persistent memory
│   ├── models/
│   │   └── schemas.py         # Pydantic models (request/response/internal)
│   ├── persona/
│   │   └── manager.py         # Loads persona configs from JSON files
│   └── tools/
│       ├── registry.py        # Tool registry + decorator
│       ├── task_manager.py    # Personal to-do / task management
│       ├── study_planner.py   # Study session scheduling & suggestions
│       ├── note_taker.py      # Save, search, and manage notes
│       ├── goal_tracker.py    # Set goals & track progress
│       ├── calculator.py      # Math expression evaluator
│       ├── datetime_tool.py   # Current time / date offset
│       └── web_search.py      # DuckDuckGo instant answers
├── personas/
│   ├── default.json           # "Aria" — productivity assistant
│   └── professor.json         # Academic coach persona
├── data/                      # Runtime storage (tasks, notes, goals, memory)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- A Google Gemini API key

### Local Setup

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set your API key (or edit .env)
set GEMINI_API_KEY=your_key_here        # Windows
# export GEMINI_API_KEY=your_key_here   # macOS/Linux

# 4. Run the server
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000`.

### Docker

```bash
docker-compose up --build
```

---

## API Endpoints

### `POST /chat`
Send a message to the agent.

```json
{
  "message": "Add a task to finish the ML assignment by Friday with high priority",
  "session_id": "user-123",
  "persona": "default"
}
```

**Response** includes the reply, persona used, and full reasoning trace:
```json
{
  "reply": "Task added: 'Finish ML assignment' (priority: high, due: 2026-02-20) [id: a1b2c3d4]",
  "session_id": "user-123",
  "steps": [
    {"step_type": "reasoning", "content": "The user wants to add a task with a deadline and priority..."},
    {"step_type": "plan", "content": "Planning to use 1 tool(s)"},
    {"step_type": "tool_call", "content": "Calling task_manager({action: 'add', ...})"},
    {"step_type": "tool_result", "content": "Task added: 'Finish ML assignment' ..."},
    {"step_type": "response", "content": "Done! I've added your task..."}
  ],
  "persona": "Aria"
}
```

**Example conversations:**
```
"Show me all my tasks"
"Create a study plan for Math, Physics, and AI with 4 hours per day"
"Save a note: Backpropagation is the chain rule applied layer by layer. Tag it ml,deeplearning"
"Set a goal to complete the Python course by March 1st"
"Update my Python course goal to 40% — just finished functions chapter"
"Search my notes for backpropagation"
"What day is it 30 days from now?"
```

### `GET /health`
Returns `{"status": "ok", "version": "1.0.0"}`.

### `GET /personas`
Lists all available personas with name, description, and tone.

### `GET /sessions`
Lists all session IDs with stored memory.

### `DELETE /memory/{session_id}`
Clears conversation memory for a given session.

---

## Design Decisions

| Decision | Rationale |
|---|---|
| **No LangChain/frameworks** | Keeps the agent loop transparent and explainable |
| **Gemini via `google-generativeai`** | Direct SDK, minimal abstraction |
| **JSON file memory** | Simple, portable, no database dependency |
| **Persona as JSON files** | Easy to add/swap without code changes |
| **Tool registry with decorators** | Clean pattern — add a tool = add a file |
| **Full reasoning trace in response** | Makes agent behavior inspectable and debuggable |

---

## Adding a New Tool

Create a file in `app/tools/` and use the `@registry.register` decorator:

```python
from app.tools.registry import registry

@registry.register(
    name="my_tool",
    description="What this tool does",
    parameters={"param1": "Description of param1"},
)
def my_tool(param1: str) -> str:
    return f"Result for {param1}"
```

Then import it in `app/agent/core.py` so it self-registers:
```python
import app.tools.my_tool  # noqa: F401
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | — | Google Gemini API key |
| `GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model name |
| `MAX_REASONING_STEPS` | `5` | Max agent loop iterations |
| `DEFAULT_PERSONA` | `default` | Persona to use when none specified |
| `MAX_MEMORY_ITEMS` | `200` | Max memory entries per session |
