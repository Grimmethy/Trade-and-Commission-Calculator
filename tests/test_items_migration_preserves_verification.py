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

    def test_rebuild_keeps_each_row_verification_and_identity(self):
        """Three rows with differing verified/verify_note values must each keep
        their own flag and note through the rebuild. This kills mutants that
        reset verified to 0, drop verify_note to NULL, or misalign values
        across rows (e.g. by shifting or using a constant)."""
        self._make_old_db(
            OLD_ITEMS_DDL_WITH_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source, verified, verify_note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?), (?, ?, ?, ?, ?, ?, ?, ?), (?, ?, ?, ?, ?, ?, ?, ?)",
            (10, 1, "A", "Alpha", 10.0, "manual", 1, "checked",
             20, 1, "B", "Beta", 20.0, "catalog", 0, None,
             30, 1, "A", "Gamma", 30.0, "manual", 1, "second"),
        )
        asyncio.run(db.init_db())
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute(
                    "SELECT id, verified, verify_note FROM items ORDER BY id"
                )
                return await cur.fetchall()
        rows = asyncio.run(go())
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0][0], 10)
        self.assertEqual(rows[0][1], 1)
        self.assertEqual(rows[0][2], "checked")
        self.assertEqual(rows[1][0], 20)
        self.assertEqual(rows[1][1], 0)
        self.assertIsNone(rows[1][2])
        self.assertEqual(rows[2][0], 30)
        self.assertEqual(rows[2][1], 1)
        self.assertEqual(rows[2][2], "second")

    def test_rebuild_keeps_id_and_created_at(self):
        """Row identity (id) and creation timestamp must survive the rebuild.
        This kills mutants that reset ids or use datetime('now') for created_at."""
        self._make_old_db(
            OLD_ITEMS_DDL_WITH_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source, verified, verify_note, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (100, 1, "A", "Alpha", 10.0, "manual", 1, "checked", "2024-01-01 00:00:00"),
        )
        asyncio.run(db.init_db())
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute(
                    "SELECT id, created_at FROM items WHERE id = 100"
                )
                return await cur.fetchone()
        row = asyncio.run(go())
        self.assertEqual(row[0], 100)
        self.assertEqual(row[1], "2024-01-01 00:00:00")

    def test_rebuild_keeps_room_cascade(self):
        """The FK from items.room_id to rooms(id) must keep ON DELETE CASCADE.
        This kills mutants that drop the cascade clause during the rebuild."""
        self._make_old_db(
            OLD_ITEMS_DDL_WITH_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source, verified, verify_note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (1, 1, "A", "Widget", 10.0, "manual", 1, "checked"),
        )
        asyncio.run(db.init_db())
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                cur = await conn.execute("PRAGMA foreign_key_list(items)")
                return await cur.fetchall()
        fks = asyncio.run(go())
        room_fk = [fk for fk in fks if fk[3] == "room_id"]
        self.assertEqual(len(room_fk), 1)
        # PRAGMA foreign_key_list returns: (id, seq, table, from, to, on_update, on_delete, action)
        # Index 6 is on_delete, index 7 is action (cascading flag)
        self.assertIn("CASCADE", room_fk[0][6])

    def test_rebuild_preserves_new_columns(self):
        """Columns added by the rebuild (commission_id, condition, inventory_code,
        inventory_stock, source_url) must exist and have proper defaults/NULLs
        for items from the old shape. This catches mutants that drop these
        columns or fail to set their defaults."""
        self._make_old_db(
            OLD_ITEMS_DDL_WITH_VERIFY,
            "INSERT INTO items (id, room_id, side, name, unit_price, source, verified, verify_note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (1, 1, "A", "Widget", 10.0, "manual", 1, "checked"),
        )
        asyncio.run(db.init_db())
        async def go():
            async with aiosqlite.connect(self.path) as conn:
                # Check that the new columns exist and have proper values
                cur = await conn.execute(
                    "SELECT commission_id, condition, inventory_code, inventory_stock, source_url "
                    "FROM items WHERE id = 1"
                )
                return await cur.fetchone()
        row = asyncio.run(go())
        self.assertIsNone(row[0])  # commission_id
        self.assertEqual(row[1], "assembled")  # condition default
        self.assertIsNone(row[2])  # inventory_code (not in old shape)
        self.assertIsNone(row[3])  # inventory_stock (not in old shape)
        self.assertIsNone(row[4])  # source_url (not in old shape)


if __name__ == "__main__":
    unittest.main()
