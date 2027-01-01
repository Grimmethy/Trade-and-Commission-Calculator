# trade-calculator: tests/

<!-- wiki-index:start -->
Back to the [[doc/index/trade-calculator|repo map]].

## test

- `tests/test_add_item_form_template.py` -- It contains Python unittest tests that parse an HTML template and verify its structural properties.
- `tests/test_catalog_price_schema.py` -- Tests that catalog_items gains four new columns via idempotent migrations with a CHECK constraint on price_status.
- `tests/test_catalog_refresh_diff_template.py` -- A Python unittest file that renders the catalog refresh diff template with Jinja2 to verify its output.
- `tests/test_commission_inventory.py` -- It contains Python unit tests for adding inventory items to commissions by code or name.
- `tests/test_commission_verify.py` -- Tests commission sheet returned checkbox, note saving, progress count, and read-only public state.
- `tests/test_db.py` -- Tests that seed loading inserts rows, uses batched writes, and is idempotent.
- `tests/test_db_import_guard.py` -- Tests verifying app.db raises RuntimeError naming .venv/bin/python when aiosqlite is missing.
- `tests/test_db_source_url.py` -- Tests that the items table has a nullable source_url column and that old rows read as null.
- `tests/test_inventory_link_get.py` -- Tests verify _get, search_stock, and lookup_stock raise HTTPException 502 on connection errors and parse valid JSON.
- `tests/test_inventory_link_status.py` -- Tests verify GET /api/inventory/status returns ok false when the inventory plugin raises connection, type, or HTTP exceptions.
- `tests/test_inventory_stock.py` -- Tests inventory stock verification, database fields, same-side quantity merging, and coverage gap logging.
- `tests/test_item_scope.py` -- It contains Python unittest tests verifying that a trade-room socket cannot access items in other rooms or commissions.
- `tests/test_item_source_link.py` -- Unit tests for is_http_url, resolve_source_link, and resolve_source_url functions.
- `tests/test_items_migration_preserves_verification.py` -- Tests that the items table migration preserves verified and verify_note columns when rebuilding.
- `tests/test_migration_pragma_count.py` -- Tests that a migration adds missing columns, counts PRAGMA and ALTER TABLE calls, and leaves existing rows unchanged.
- `tests/test_mode.py` -- Tests verify public mode hides private routes, blocks mutations, enforces rate limits, and uses public as default.
- `tests/test_pinned.py` -- Tests for load_pinned_links() failure logging in app/pinned.py using unittest.TestCase.
- `tests/test_pinned_links.py` -- Tests for pinned links loading, validation, and home page rendering.
- `tests/test_pricing.py` -- It contains Python unit tests for pricing functions like apply_condition, compute_balance, and compute_totals.
- `tests/test_private_refresh.py` -- It tests POSTing refresh results to a private endpoint, validating input and storing pending diffs.
- `tests/test_rooms.py` -- Characterization tests for create_room's room-code retry loop using a fake database.
- `tests/test_rooms_code_retry.py` -- Tests that room code creation retries on collision and raises RuntimeError after 10 attempts.
- `tests/test_rooms_rename.py` -- A unittest test file verifying room rename behavior including side renaming and code renaming.
- `tests/test_rooms_schema_unique.py` -- Tests that the rooms table code column is declared UNIQUE and NOT NULL in the database schema.
- `tests/test_source_url.py` -- It contains unittest test cases for validate_source_url, Item.to_dict, and catalog source_url copy logic.
- `tests/test_trade_item_links.py` -- A Python unittest file verifying that a JavaScript file contains specific security-related attributes and lacks innerHTML usage.
- `tests/test_unique_code_for_slug.py` -- Tests that _unique_code_for_slug returns the lowest free base-N suffix, excludes the own row, and escapes LIKE wildcards.
- `tests/test_unique_code_mutants.py` -- Tests that mutating _unique_code_for_slug in app/rooms.py causes existing tests to fail.
- `tests/test_ws_reconnect.py` -- Tests verify WebSocket reconnect resyncs missed edits and static checks on trade.js for banner, bounded reconnect, and no polling.
<!-- wiki-index:end -->
