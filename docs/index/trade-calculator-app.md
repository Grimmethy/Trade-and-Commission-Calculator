# trade-calculator: app/

<!-- wiki-index:start -->
Back to the [[doc/index/trade-calculator|repo map]].

## catalog

- `app/catalog.py` -- The file defines async functions querying a SQLite catalog database for IPs, factions, units, and kit size gaps.
- `app/catalog_import.py` -- It imports product data from Excel files into a SQLite database, handling price parsing and conflict resolution.

## other

- `app/commissions.py` -- Defines async functions to create, read, list, update, and delete commissions and their items in a database.
- `app/db.py` -- The file defines SQLite schema for rooms, catalog items, commissions, items, inventory, and related tables.
- `app/item_source_link.py` -- Defines is_http_url, resolve_source_link, and resolve_source_url functions for URL validation and resolution.
- `app/main.py` -- app/main.py defines a FastAPI app with routers, middleware, and health endpoints.
- `app/mode.py` -- Defines public and private modes, an allowlist of public routes, a room creation rate limiter, and a client IP extraction function.
- `app/models.py` -- It defines six dataclasses: Item, Room, Commission, CatalogItem, InventoryPhoto, and InventoryItem.
- `app/pending_diffs.py` -- pending_diffs.py provides an in-memory store for price-read results awaiting review.
- `app/pinned.py` -- Defines pinned link loading from a JSON file with validation, path override, and a ten-link maximum.
- `app/pricing.py` -- The file defines pricing functions, constants, and dataclasses for a trading application.
- `app/rooms.py` -- The file defines async functions for creating, retrieving, listing, and updating rooms and items in a SQLite database.
- `app/source_url.py` -- A Python module that validates and normalizes HTTP/HTTPS source URLs, returning the stripped URL or None.
- `app/websocket_manager.py` -- Defines a ConnectionManager class with connect, disconnect, send_to, and broadcast methods, plus a module-level manager instance.
<!-- wiki-index:end -->
