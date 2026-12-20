# trade-calculator: app/routers/

<!-- wiki-index:start -->
Back to the [[doc/index/trade-calculator|repo map]].

## files

- `app/routers/__init__.py` -- an empty file
- `app/routers/catalog.py` -- Defines FastAPI endpoints for listing catalog IPs, factions, units, kit size gaps, and searching, plus patching models per box.
- `app/routers/commissions.py` -- Defines FastAPI routes for commission CRUD, item management, and inventory integration.
- `app/routers/gaps.py` -- Defines FastAPI endpoints to list coverage gaps from a database and mark individual gaps as synced.
- `app/routers/inventory_link.py` -- A FastAPI router providing read-only inventory endpoints that bridge to an external inventory plugin service.
- `app/routers/rooms.py` -- Defines FastAPI routes for creating, viewing, renaming, and deleting trade rooms with HTML responses.
- `app/routers/ws.py` -- Defines a FastAPI WebSocket router handling room state, item CRUD, venue, and commission operations.
<!-- wiki-index:end -->
