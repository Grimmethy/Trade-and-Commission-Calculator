# Codebase Map

Where each file of trade-calculator is, and what it is for. Written once by the wiki index from git's file list; add or correct
rows by hand. The last column of each table, Context, holds wiki links only.

## Section 1 — root folder

| File | What it is for | Context |
|---|---|---|
| `.env.example` | Defines database path, scraper root, directory paths, printer model, and eBay shipping configuration variables. | [[doc/index/trade-calculator-root]] |
| `.gitignore` | Excludes Python caches, virtual environments, SQLite databases, logs, photos, exports, labels, data files, instances, queue, and task domains. | [[doc/index/trade-calculator-root]] |
| `CLAUDE.md` | It instructs to never expose private routes, never write inventory data, and run tests with pytest. | [[doc/index/trade-calculator-root]] |
| `Dockerfile` | It defines a Python 3.12 container that installs requirements, sets a database path, exposes port 8080, and runs uvicorn. | [[doc/index/trade-calculator-root]] |
| `LICENSE` | It grants MIT license rights to use, copy, modify, merge, publish, distribute, sublicense, and sell the software. | [[doc/index/trade-calculator-root]] |
| `README.md` | A web app for negotiating miniatures trades in real time via WebSocket, with a Warhammer catalog import and private/public deployment modes. | [[doc/index/trade-calculator-root]] |
| `fly.toml` | Configures a Fly.io app named trade-calculator with database mount, HTTP service on port 8080, and 1 shared CPU with 256MB memory. | [[doc/index/trade-calculator-root]] |
| `register.js` | It is an empty module export with comments stating it is a no-op plugin with no task sources. | [[doc/index/trade-calculator-root]] |
| `requirements.txt` | Lists Python package dependencies with minimum version constraints for a web application project. | [[doc/index/trade-calculator-root]] |
| `run.sh` | It runs a Python uvicorn server on port 7462 or 7463 with a private or public database. | [[doc/index/trade-calculator-root]] |
| `start.bat` | It configures host 127.0.0.1 and port 8000, opens that URL in a browser, and launches the uvicorn server using Python. | [[doc/index/trade-calculator-root]] |

## Section 2 — `Docs/`

| File | What it is for | Context |
|---|---|---|
| `Docs/OBSERVABILITY_FIX_CANDIDATES.md` | Lists two observability fixes: logging a silent catch block and adding a timeout to a loop. | [[doc/index/trade-calculator-docs]] |
| `Docs/commissions-batch-insert-notes.md` | The file documents grep results, transaction checks, and schema analysis for a create_commission function, concluding no batch caller exists. | [[doc/index/trade-calculator-docs]] |

## Section 3 — `app/`

| File | What it is for | Context |
|---|---|---|
| `app/catalog.py` | The file defines async functions querying a SQLite catalog database for IPs, factions, units, and kit size gaps. | [[doc/index/trade-calculator-app]] |
| `app/catalog_import.py` | It imports product data from Excel files into a SQLite database, handling price parsing and conflict resolution. | [[doc/index/trade-calculator-app]] |
| `app/commissions.py` | It defines async functions to create, read, list, update, and delete commissions and their associated items in a database. | [[doc/index/trade-calculator-app]] |
| `app/db.py` | The file defines SQLite schema for rooms, catalog, commissions, items, inventory, and related tables using aiosqlite. | [[doc/index/trade-calculator-app]] |
| `app/item_source_link.py` | It defines two functions that validate HTTP URLs and resolve a source link by preferring a website link over a manual URL. | [[doc/index/trade-calculator-app]] |
| `app/main.py` | It defines a FastAPI app with routers, a gate middleware, and endpoints for health, manifest, and service worker. | [[doc/index/trade-calculator-app]] |
| `app/mode.py` | Defines public and private modes, an allowlist of public routes, a room creation rate limiter, and a client IP extraction function. | [[doc/index/trade-calculator-app]] |
| `app/models.py` | It defines six dataclasses: Item, Room, Commission, CatalogItem, InventoryPhoto, and InventoryItem. | [[doc/index/trade-calculator-app]] |
| `app/pinned.py` | Defines pinned link loading from a JSON file with validation, path override, and a ten-link maximum. | [[doc/index/trade-calculator-app]] |
| `app/pricing.py` | The file defines pricing functions, constants, and dataclasses for a trading application. | [[doc/index/trade-calculator-app]] |
| `app/rooms.py` | Defines async functions for creating, retrieving, listing, and updating rooms and their items in a SQLite database. | [[doc/index/trade-calculator-app]] |
| `app/source_url.py` | A Python module that validates and normalizes HTTP/HTTPS source URLs, returning the stripped URL or None. | [[doc/index/trade-calculator-app]] |
| `app/websocket_manager.py` | Defines a ConnectionManager class with connect, disconnect, send_to, and broadcast methods, plus a module-level manager instance. | [[doc/index/trade-calculator-app]] |

## Section 4 — `app/routers/`

| File | What it is for | Context |
|---|---|---|
| `app/routers/__init__.py` | an empty file | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/catalog.py` | Defines FastAPI endpoints for listing catalog IPs, factions, units, kit size gaps, and searching, plus patching models per box. | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/commissions.py` | Defines FastAPI routes for commission CRUD, item management, and inventory integration. | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/gaps.py` | Defines FastAPI endpoints to list coverage gaps from a database and mark individual gaps as synced. | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/inventory_link.py` | A FastAPI router providing read-only inventory endpoints that bridge to an external inventory plugin service. | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/rooms.py` | Defines FastAPI routes for creating, viewing, renaming, and deleting trade rooms with HTML responses. | [[doc/index/trade-calculator-app-routers]] |
| `app/routers/ws.py` | Defines a FastAPI WebSocket router handling room state, item CRUD, venue, and commission operations. | [[doc/index/trade-calculator-app-routers]] |

## Section 5 — `app/static/`

| File | What it is for | Context |
|---|---|---|
| `app/static/commission.js` | A JavaScript file providing client-side functionality for commission management including search, rename, and verification features. | [[doc/index/trade-calculator-app-static]] |
| `app/static/stock.js` | A private-mode script that searches inventory items and populates manual-entry fields with the item code, name, and listed price. | [[doc/index/trade-calculator-app-static]] |
| `app/static/style.css` | The file defines CSS styles for a web application with classes for home, history, room, items, catalog search, and kit information. | [[doc/index/trade-calculator-app-static]] |
| `app/static/sw.js` | A service worker that skips waiting on install, claims clients on activate, and intercepts all fetches without handling them. | [[doc/index/trade-calculator-app-static]] |
| `app/static/trade.js` | The file defines a WebSocket client for a trading room with connection management, state rendering, and commission configuration UI. | [[doc/index/trade-calculator-app-static]] |

## Section 6 — `app/templates/`

| File | What it is for | Context |
|---|---|---|
| `app/templates/commission_detail.html` | A Jinja2 HTML template for a commission detail page with totals, settings forms, and an item list. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/commission_print.html` | A Jinja2 HTML template rendering a commission verification sheet with totals, payment goods, and a model checklist. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/add_item_form.html` | An HTML form with search, browse, kit, manual fields, and quantity/price inputs to add an item. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/commissions_list.html` | It displays a list of painting commissions with a form to start a new one, showing code, painter name, status, item count, and a delete button. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/history.html` | It displays a list of past trades with links, totals, item counts, delete buttons, and dates. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/home.html` | An HTML page titled Trade Calculator with a form to start a trade room, pinned links, and conditional history links. | [[doc/index/trade-calculator-app-templates]] |
| `app/templates/trade_room.html` | A Jinja2 HTML template for a trade calculator room with venue, commission, item lists, and totals sections. | [[doc/index/trade-calculator-app-templates]] |

## Section 7 — `data/`

| File | What it is for | Context |
|---|---|---|
| `data/catalog_seed.json` | It lists Warhammer miniatures with prices, links, and images from Age of Sigmar and Horus Heresy factions. | [[doc/index/trade-calculator-data]] |

## Section 8 — `docs/`

| File | What it is for | Context |
|---|---|---|
| `docs/go-live.md` | A deployment checklist for a trade calculator service covering DNS migration, tunneling, and verification steps. | [[doc/index/trade-calculator-docs-2]] |

## Section 9 — `scripts/`

| File | What it is for | Context |
|---|---|---|
| `scripts/export_kit_size_gap_urls.py` | Fetches kit-size gaps from a local URL and prints item URLs and the top 20 items ranked by demand. | [[doc/index/trade-calculator-scripts]] |
| `scripts/import_catalog.py` | Imports WarhammerScraper xlsx catalogs into a SQLite database, optionally writing a JSON seed snapshot. | [[doc/index/trade-calculator-scripts]] |
| `scripts/ws_smoke_test.py` | A Python script that connects two WebSocket clients to a room and verifies live state synchronization. | [[doc/index/trade-calculator-scripts]] |

## Section 10 — `scripts/systemd/`

| File | What it is for | Context |
|---|---|---|
| `scripts/systemd/trade-calculator-public.service` | description withheld by the privacy check | [[doc/index/trade-calculator-scripts-systemd]] |

## Section 11 — `task-logs/`

| File | What it is for | Context |
|---|---|---|
| `task-logs/observability-trade-calculator-unguarded-long-running-loop-app-rooms-py-134.json` | A JSON observability task log tracking a long-running loop issue in app/rooms.py line 134. | [[doc/index/trade-calculator-task-logs]] |

## Section 12 — `tests/`

| File | What it is for | Context |
|---|---|---|
| `tests/test_add_item_form_template.py` | It contains Python unittest tests that parse an HTML template and verify its structural properties. | [[doc/index/trade-calculator-tests]] |
| `tests/test_catalog_price_schema.py` | Tests that catalog_items gains four new columns via idempotent migrations with a CHECK constraint on price_status. | [[doc/index/trade-calculator-tests]] |
| `tests/test_commission_inventory.py` | It contains Python unit tests for adding inventory items to commissions by code or name. | [[doc/index/trade-calculator-tests]] |
| `tests/test_commission_verify.py` | Tests commission sheet returned checkbox, note saving, progress count, and read-only public state. | [[doc/index/trade-calculator-tests]] |
| `tests/test_db_source_url.py` | Tests that the items table has a nullable source_url column and that old rows read as null. | [[doc/index/trade-calculator-tests]] |
| `tests/test_inventory_link_status.py` | Tests verify GET /api/inventory/status returns ok false when the inventory plugin raises connection, type, or HTTP exceptions. | [[doc/index/trade-calculator-tests]] |
| `tests/test_inventory_stock.py` | Tests inventory stock verification, database fields, same-side quantity merging, and coverage gap logging. | [[doc/index/trade-calculator-tests]] |
| `tests/test_item_source_link.py` | Tests for is_http_url and resolve_source_link functions in app.item_source_link. | [[doc/index/trade-calculator-tests]] |
| `tests/test_mode.py` | Tests verify public mode hides private routes, blocks mutations, enforces rate limits, and uses public as default. | [[doc/index/trade-calculator-tests]] |
| `tests/test_pinned_links.py` | Tests for pinned links loading and home page rendering using unittest. | [[doc/index/trade-calculator-tests]] |
| `tests/test_pricing.py` | It contains Python unit tests for pricing functions like apply_condition, compute_balance, and compute_totals. | [[doc/index/trade-calculator-tests]] |
| `tests/test_rooms_code_retry.py` | Tests that room code creation retries on collision and raises RuntimeError after 10 attempts. | [[doc/index/trade-calculator-tests]] |
| `tests/test_rooms_rename.py` | A unittest test file verifying room rename behavior including side renaming and code renaming. | [[doc/index/trade-calculator-tests]] |
| `tests/test_rooms_schema_unique.py` | Tests that the rooms table code column is declared UNIQUE and NOT NULL in the database schema. | [[doc/index/trade-calculator-tests]] |
| `tests/test_source_url.py` | It contains unittest test cases for validate_source_url, Item.to_dict, and catalog source_url copy logic. | [[doc/index/trade-calculator-tests]] |
| `tests/test_trade_item_links.py` | A Python unittest file verifying that a JavaScript file contains specific security-related attributes and lacks innerHTML usage. | [[doc/index/trade-calculator-tests]] |
| `tests/test_ws_reconnect.py` | Tests verify WebSocket reconnect resyncs missed edits and static checks on trade.js for banner, bounded reconnect, and no polling. | [[doc/index/trade-calculator-tests]] |

## Section 13 — `ui/`

| File | What it is for | Context |
|---|---|---|
| `ui/trade-tab.js` | It registers a plugin tab renderer that starts a trade calculator server and embeds it in an iframe. | [[doc/index/trade-calculator-ui]] |

## Section 14 — folders of binary or data files

| File | What it is for | Context |
|---|---|---|
| `app/static/branding/` | 3 binary or data file(s) | [[doc/index/trade-calculator]] |
