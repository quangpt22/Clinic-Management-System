from datetime import datetime

_demo_time = None

def now():
    """The current time, or the demo time if one was set."""
    return _demo_time or datetime.now()

def set_demo_time(value):
    """Accepts a datetime, an ISO text like '2026-12-20T08:00', or None/empty to go back to real time."""
    global _demo_time
    if isinstance(value, str):
        value = datetime.fromisoformat(value) if value.strip() else None
    _demo_time = value