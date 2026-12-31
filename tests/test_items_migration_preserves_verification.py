import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path

import aiosqlite

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import db  # noqa: E402


# Pre-commission shape: room_id is NOT NULL, so the rebuild in
# _migrate_items_table_for_commissions runs.
OLD_ITEMS_DDL_WITH_VERIFY = """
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
    verified          INTEGER NOT NULL DEFAULT 0,
    verify_note       TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

OLD_ITEMS_DDL_NO_VERIFY = """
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


class ItemsMigrationPreservesVerificationTests(unittest.TestCase):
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

    def _make_old_db(self, ddl, insert_sql=None, params=None):
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                await conn.executescript(ddl)
                if insert_sql:
                    await conn.execute(insert_sql, params)
                await conn.commit()
        asyncio.run(go())

    def _read_items(self):
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute(
                    "SELECT id, verified, verify_note FROM items ORDER BY id"
                )
                return await cur.fetchall()
        return asyncio.run(go())

    def test_rebuild_keeps_verified_and_verify_note(self):
        self._make_old_db(
            OLD_ITEMS_DDL_WITH_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source, verified, verify_note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (1, 1, "A", "Widget", 10.0, "manual", 1, "checked"),
        )
        asyncio.run(db.init_db())
        rows = self._read_items()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 1)
        self.assertEqual(rows[0][2], "checked")

    def test_rebuild_without_verify_columns_completes(self):
        self._make_old_db(
            OLD_ITEMS_DDL_NO_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (1, 1, "A", "Widget", 10.0, "manual"),
        )
        asyncio.run(db.init_db())
        rows = self._read_items()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][1], 0)
        self.assertIsNone(rows[0][2])


if __name__ == "__main__":
    unittest.main()
