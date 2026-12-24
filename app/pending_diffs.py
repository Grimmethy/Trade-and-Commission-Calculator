"""In-memory store for price-read results waiting to be reviewed.

A stored result changes nothing live. Nothing here persists to disk: a restart
loses pending diffs (persistence is a later item).
"""
from __future__ import annotations

import threading
from datetime import datetime

from app.schemas.price_refresh import PriceReadResult


class PendingDiffStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._items: list[dict] = []
        self._next_id = 1

    def add(self, result: PriceReadResult, received_at: datetime) -> dict:
        with self._lock:
            record = {
                "id": self._next_id,
                **result.model_dump(),
                "received_at": received_at.isoformat(),
            }
            self._items.append(record)
            self._next_id += 1
            return dict(record)

    def snapshot(self) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._items]

    def clear(self) -> None:
        with self._lock:
            self._items.clear()
            self._next_id = 1


store = PendingDiffStore()
