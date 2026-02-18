"""
Date/time tool – returns current date, time, or performs date arithmetic.
"""

from datetime import datetime, timedelta

from app.tools.registry import registry


@registry.register(
    name="datetime",
    description="Get the current date and time, or compute a date offset. "
                "Use action='now' for current time, action='offset' with days=N "
                "to add/subtract days from today.",
    parameters={
        "action": "'now' to get current datetime, 'offset' to add days",
        "days": "(optional) integer number of days to offset, e.g. -7 or 30",
    },
)
def datetime_tool(action: str = "now", days: int = 0) -> str:
    now = datetime.utcnow()
    if action == "offset":
        target = now + timedelta(days=int(days))
        return target.strftime("%Y-%m-%d %H:%M:%S UTC")
    return now.strftime("%Y-%m-%d %H:%M:%S UTC")
