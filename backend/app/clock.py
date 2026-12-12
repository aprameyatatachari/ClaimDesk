"""Clock helper keeping timestamps naive and in the demo's IST convention."""

from __future__ import annotations

from datetime import datetime


def now_naive() -> datetime:
    """Return the current local wall-clock time without timezone information."""

    return datetime.now().replace(microsecond=0)


def now_iso() -> str:
    """Return the current wall-clock time as an ISO string without a timezone suffix."""

    return now_naive().isoformat()
