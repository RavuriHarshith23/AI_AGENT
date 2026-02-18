"""
Calculator tool – evaluates simple math expressions safely.
"""

from app.tools.registry import registry


@registry.register(
    name="calculator",
    description="Evaluate a mathematical expression and return the numeric result. "
                "Supports +, -, *, /, **, parentheses, and common math functions.",
    parameters={"expression": "A mathematical expression string, e.g. '2 + 3 * 4'"},
)
def calculator(expression: str) -> str:
    import math

    allowed_names = {
        k: v for k, v in math.__dict__.items() if not k.startswith("_")
    }
    allowed_names["abs"] = abs
    allowed_names["round"] = round

    try:
        result = eval(expression, {"__builtins__": {}}, allowed_names)  # noqa: S307
        return f"{result}"
    except Exception as exc:
        return f"Error evaluating expression: {exc}"
