"""
Tool Registry
--------------
Central registry where tools are registered and discovered dynamically.
Each tool is a callable with metadata (name, description, parameter schema).
The agent inspects this registry to decide which tools are available.
"""

from __future__ import annotations

import inspect
from typing import Any, Callable


class ToolSpec:
    """Metadata wrapper around a callable tool function."""

    def __init__(
        self,
        name: str,
        description: str,
        func: Callable[..., Any],
        parameters: dict[str, str],
    ):
        self.name = name
        self.description = description
        self.func = func
        self.parameters = parameters  # {param_name: description}

    def to_schema(self) -> dict[str, Any]:
        """Return a JSON-serialisable description for the LLM prompt."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }

    async def execute(self, **kwargs: Any) -> str:
        """Run the tool function (supports sync and async callables)."""
        if inspect.iscoroutinefunction(self.func):
            result = await self.func(**kwargs)
        else:
            result = self.func(**kwargs)
        return str(result)


class ToolRegistry:
    """Singleton-style registry that holds all available tools."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    # ── decorator for easy registration ────────────────────────────────
    def register(
        self,
        name: str,
        description: str,
        parameters: dict[str, str] | None = None,
    ) -> Callable:
        """Decorator that registers a function as a tool."""

        def decorator(func: Callable) -> Callable:
            spec = ToolSpec(
                name=name,
                description=description,
                func=func,
                parameters=parameters or {},
            )
            self._tools[name] = spec
            return func

        return decorator

    # ── lookup helpers ─────────────────────────────────────────────────
    def get(self, name: str) -> ToolSpec | None:
        return self._tools.get(name)

    def list_tools(self) -> list[ToolSpec]:
        return list(self._tools.values())

    def list_schemas(self) -> list[dict[str, Any]]:
        """Return schemas for all tools (used in LLM prompts)."""
        return [t.to_schema() for t in self._tools.values()]


# ── Global registry instance ───────────────────────────────────────────
registry = ToolRegistry()
