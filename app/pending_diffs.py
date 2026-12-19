"""In-memory store for pending price-refresh diffs.

A pending diff is a price-read result that has been received but not yet
applied to the catalog. The refresh pipeline applies these in a later stage;
until then they live here.

This is intentionally ephemeral -- no persistence, no database, no external
dependencies. If the process restarts the diffs are lost and the agent must
re-read. That is fine for this stage (P-23: build in stages).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

_pending: list[dict[str, Any]] = []


def store(result: dict[str, Any]) -> None:
    """Append a validated result to the pending-diff list."""
    entry = dict(result)
    entry["received_at"] = datetime.now(timezone.utc).isoformat()
    _pending.append(entry)


def list_pending() -> list[dict[str, Any]]:
    """Return a shallow copy of the pending diff list."""
    return list(_pending)


def clear() -> None:
    """Drop all pending diffs. Used by tests and by the apply stage later."""
    _pending.clear()


def count() -> int:
    return len(_pending)
