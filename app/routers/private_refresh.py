"""Private-only endpoints for the catalog price-refresh pipeline.

Two routes:

* ``GET /private/refresh/worklist`` -- the list of catalog items the agent
  should read next (those with no verified price, or a stale one).
* ``POST /private/refresh/results`` -- the agent posts its read results.

These are **private-only**: the public instance's allowlist in ``app/mode.py``
does not include the ``/private`` prefix, so a public request hits the
``gate`` middleware and gets a 404 before the router even sees it. No extra
auth is implemented for this stage.

Schema validation is strict (P-8): wrong-shaped payloads are rejected with a
422 and a clear message, before any storage is touched.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app import pending_diffs
from app.schemas.price_refresh import PriceReadBatch

router = APIRouter(prefix="/private/refresh", tags=["private-refresh"])


@router.get("/worklist")
async def get_worklist() -> list[dict]:
    """Items the agent should price-read next.

    Returns catalog rows where the price has not been verified yet, or where
    the existing price is flagged stale. The list is ordered so the most
    frequently-needed items come first.
    """
    from app.db import get_db

    db = get_db()
    rows = await (
        await db.execute(
            """\
            SELECT id, item_name, faction, ip, box_price, price_status
              FROM catalog_items
             WHERE price_status IS NULL OR price_status = 'stale'
             ORDER BY id ASC\
            """
        )
    ).fetchall()
    return [
        {
            "catalog_item_id": r["id"],
            "item_name": r["item_name"],
            "faction": r["faction"],
            "ip": r["ip"],
            "last_known_price": r["box_price"],
            "price_status": r["price_status"],
        }
        for r in rows
    ]


@router.post("/results", status_code=201)
async def post_results(request: Request) -> dict:
    """Receive a price-read result batch from the Chrome-driving agent.

    Body is a JSON object with a ``results`` key containing a non-empty list
    of ``{item, price, status, new_name?, new_link?}`` entries. Wrong shapes
    are rejected with 422 before any storage is touched (P-8).
    """
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Request body is not valid JSON: {exc}")

    try:
        validated = PriceReadBatch(**body)
    except Exception as exc:
        # Pydantic raises ValidationError; surface the field-level message.
        msgs = []
        for v in exc.errors():
            field = ".".join(str(p) for p in v.get("loc", ())) or "(body)"
            msgs.append(f"{field}: {v['msg']}")
        raise HTTPException(status_code=422, detail=f"Request body does not match the expected schema: {'; '.join(msgs)}")

    for entry in validated.results:
        pending_diffs.store(entry.model_dump())

    return {"stored": len(validated.results)}
