import asyncio
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

import aiosqlite

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402


# Old-shape schema: the commission/catalog columns are missing so the
# migration has real work to do.
OLD_SCHEMA = """
CREATE TABLE rooms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);
CREATE TABLE items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    name TEXT NOT NULL
);
CREATE TABLE catalog_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);
"""

# The migration list touches items, rooms and catalog_items.
DISTINCT_MIGRATION_TABLES = 3

# Every column app/db.py::_migrate_existing_columns declares, per table.
# OLD_SCHEMA lacks all of them, so each one must be ALTERed in on the first run.
MIGRATED_COLUMNS = {
    "items": ["condition", "inventory_code", "inventory_stock", "source_url"],
    "rooms": [
        "trade_venue",
        "in_person_differential",
        "online_differential",
        "commission_side",
        "commission_type",
        "commission_rate",
        "commission_base",
        "commission_flat_amount",
    ],
    "catalog_items": ["last_verified_at", "price_status", "previous_price", "previous_link"],
}
EXPECTED_ALTERS = sum(len(columns) for columns in MIGRATED_COLUMNS.values())


class _CountingConn:
    """Thin wrapper that counts PRAGMA table_info and ALTER TABLE statements."""

    def __init__(self, conn):
        self._conn = conn
        self.pragma_table_info = 0
        self.alter_table = 0

    async def execute(self, sql, *args):
        head = sql.lstrip().upper()
        if head.startswith("PRAGMA TABLE_INFO"):
            self.pragma_table_info += 1
        elif head.startswith("ALTER TABLE"):
            self.alter_table += 1
        return await self._conn.execute(sql, *args)

    async def commit(self):
        return await self._conn.commit()


class MigrationPragmaCountTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "old.db")
        self._orig_db = db._db
        asyncio.run(self._make_old_db())

    def tearDown(self):
        db._db = self._orig_db
        self._tmp.cleanup()

    async def _make_old_db(self):
        async with aiosqlite.connect(self.path) as conn:
            await conn.executescript(OLD_SCHEMA)
            await conn.commit()

    def _run_migration(self):
        async def go():
            conn = await aiosqlite.connect(self.path)
            conn.row_factory = aiosqlite.Row
            wrapper = _CountingConn(conn)
            db._db = wrapper
            try:
                await db._migrate_existing_columns()
            finally:
                db._db = self._orig_db
                await conn.close()
            return wrapper

        return asyncio.run(go())

    def _columns(self, table):
        con = sqlite3.connect(self.path)
        try:
            return {row[1] for row in con.execute(f"PRAGMA table_info({table})")}
        finally:
            con.close()

    def test_old_rooms_schema_gains_commission_columns_and_rerun_is_noop(self):
        first = self._run_migration()
        rooms = self._columns("rooms")
        self.assertIn("commission_base", rooms)
        self.assertIn("commission_flat_amount", rooms)
        self.assertGreater(first.alter_table, 0)

        second = self._run_migration()
        self.assertEqual(second.alter_table, 0)

    def test_table_info_runs_once_per_distinct_table(self):
        wrapper = self._run_migration()
        self.assertEqual(wrapper.pragma_table_info, DISTINCT_MIGRATION_TABLES)

    def test_every_declared_column_is_added_to_each_migrated_table(self):
        self._run_migration()
        for table, columns in MIGRATED_COLUMNS.items():
            with self.subTest(table=table):
                present = self._columns(table)
                for column in columns:
                    self.assertIn(column, present)

    def test_first_run_alters_exactly_the_missing_columns(self):
        first = self._run_migration()
        self.assertEqual(first.alter_table, EXPECTED_ALTERS)

    def test_existing_rows_survive_migration_unchanged(self):
        con = sqlite3.connect(self.path)
        try:
            con.execute("INSERT INTO rooms (id, name) VALUES (1, 'Room One')")
            con.execute("INSERT INTO items (id, room_id, name) VALUES (1, 1, 'Item One')")
            con.commit()
        finally:
            con.close()

        self._run_migration()

        con = sqlite3.connect(self.path)
        try:
            self.assertEqual(con.execute("SELECT id, name FROM rooms").fetchall(), [(1, "Room One")])
            self.assertEqual(
                con.execute("SELECT id, room_id, name FROM items").fetchall(),
                [(1, 1, "Item One")],
            )
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
