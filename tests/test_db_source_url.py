import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path

import aiosqlite

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402


OLD_ITEMS_DDL = """
CREATE TABLE items (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    room_id           INTEGER NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    side              TEXT NOT NULL CHECK (side IN ('A','B')),
    name              TEXT NOT NULL,
    qty               INTEGER NOT NULL DEFAULT 1,
    unit_price        REAL NOT NULL,
    source            TEXT NOT NULL CHECK (source IN ('catalog','manual')),
    catalog_item_id   INTEGER,
    box_price         REAL,
    models_per_box    INTEGER,
    sort_order        INTEGER NOT NULL DEFAULT 0,
    created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class SourceUrlColumnTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "test.db")
        self._orig_path = db.DATABASE_PATH
        self._orig_seed = db.CATALOG_SEED_PATH
        db.DATABASE_PATH = self.path
        db.CATALOG_SEED_PATH = Path(self._tmp.name) / "no_seed.json"
        db._db = None

    def tearDown(self):
        if db._db is not None:
            asyncio.run(db._db.close())
            db._db = None
        db.DATABASE_PATH = self._orig_path
        db.CATALOG_SEED_PATH = self._orig_seed
        self._tmp.cleanup()

    def _items_columns(self):
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute("PRAGMA table_info(items)")
                return {row[1]: row for row in await cur.fetchall()}
        return asyncio.run(go())

    def test_fresh_init_creates_nullable_source_url(self):
        asyncio.run(db.init_db())
        cols = self._items_columns()
        self.assertIn("source_url", cols)
        self.assertEqual(cols["source_url"][2], "TEXT")
        self.assertEqual(cols["source_url"][3], 0)  # not NOT NULL
        self.assertEqual(cols["source_url"][4], "NULL")  # explicit DEFAULT NULL

    def test_old_schema_database_gains_column_and_rows_read_none(self):
        async def seed_old():
            async with aiosqlite.connect(self.path) as conn:
                await conn.execute(OLD_ITEMS_DDL)
                await conn.execute(
                    "INSERT INTO items (room_id, side, name, unit_price, source) "
                    "VALUES (1, 'A', 'Old Row', 10.0, 'manual')"
                )
                await conn.commit()
        asyncio.run(seed_old())

        asyncio.run(db.init_db())

        cols = self._items_columns()
        self.assertIn("source_url", cols)

        async def read_back():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute("SELECT name, source_url FROM items")
                return await cur.fetchall()
        rows = asyncio.run(read_back())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "Old Row")
        self.assertIsNone(rows[0][1])


if __name__ == "__main__":
    unittest.main()
