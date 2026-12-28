"""Private-only endpoints for the catalog price-refresh pipeline.

Both routes are absent from the public allowlist in app/mode.py, so the public
instance answers 404 before these handlers run.

* GET  /private/refresh/worklist -- catalog items that sit on a trade list.
* POST /private/refresh/results  -- one price-read result, stored as a pending diff.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from app import pending_diffs
from app.db import get_db
from app.schemas.price_refresh import PriceReadResult

router = APIRouter(prefix="/private/refresh", tags=["private-refresh"])


@router.get("/worklist")
async def worklist() -> list[dict]:
    db = get_db()
    cursor = await db.execute(
        """
        SELECT id, ip, faction, item_name, box_price, price_status
          FROM catalog_items
         WHERE id IN (
               SELECT catalog_item_id FROM items
                WHERE room_id IS NOT NULL AND catalog_item_id IS NOT NULL)
         ORDER BY id
        """
    )
    rows = await cursor.fetchall()
    return [
        {
            "catalog_item_id": r["id"],
            "ip": r["ip"],
            "faction": r["faction"],
            "item_name": r["item_name"],
            "last_known_price": r["box_price"],
            "price_status": r["price_status"],
        }
        for r in rows
    ]


@router.post("/results", status_code=202)
async def post_result(result: PriceReadResult) -> dict:
    record = pending_diffs.store.add(result, datetime.now(timezone.utc))
    return {"stored": True, "id": record["id"]}
