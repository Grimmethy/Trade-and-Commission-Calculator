# trade-calculator: app/routers/

<!-- wiki-index:start -->
Back to the [[doc/index/trade-calculator|repo map]].

## files

- `app/routers/__init__.py` -- an empty file
- `app/routers/catalog.py` -- Defines FastAPI endpoints for listing catalog IPs, factions, units, kit size gaps, and searching, plus patching models per box.
- `app/routers/commissions.py` -- Defines FastAPI routes for commission CRUD, item management, and inventory integration.
- `app/routers/gaps.py` -- Defines FastAPI endpoints to list coverage gaps from a database and mark individual gaps as synced.
- `app/routers/inventory_link.py` -- FastAPI router bridging to an inventory plugin, with read-only item search and detail enrichment.
- `app/routers/private_refresh.py` -- private_refresh.py implements private-only endpoints for catalog price-refresh operations.
- `app/routers/rooms.py` -- Defines FastAPI routes for creating, viewing, renaming, and deleting trade rooms with HTML responses.
- `app/routers/ws.py` -- It defines a FastAPI WebSocket router handling room state, item operations, venue, and commission messages.
<!-- wiki-index:end -->
