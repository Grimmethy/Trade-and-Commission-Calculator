import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import aiosqlite

import app.db as db

SEED_ITEMS = [
    {
        "ip": "IP-A", "faction": "Fac1", "item_name": "Box One", "box_price": 25.0,
        "website_link": "https://example.test/one", "image_url": None,
        "source_file": "seed.json", "models_per_box": 5,
    },
    {
        "ip": "IP-A", "faction": "Fac1", "item_name": "Box Two", "box_price": 40.0,
        "website_link": None, "image_url": "https://example.test/two.png",
        "source_file": "seed.json",
    },
    {
        "ip": "IP-B", "faction": "Fac2", "item_name": "Box Three", "box_price": 12.5,
        "website_link": None, "image_url": None,
        "source_file": "seed.json", "models_per_box": 10,
    },
]


class SpyConnection:
    """Wraps the real aiosqlite connection and counts awaited INSERT writes."""

    def __init__(self, conn):
        self._conn = conn
        self.write_calls = 0

    async def execute(self, sql, *args):
        if "INSERT" in sql.upper():
            self.write_calls += 1
        return await self._conn.execute(sql, *args)

    async def executemany(self, sql, seq):
        if "INSERT" in sql.upper():
            self.write_calls += 1
        return await self._conn.executemany(sql, seq)

    def __getattr__(self, name):
        return getattr(self._conn, name)


class CatalogSeedTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp_dir = Path(self._tmp.name)

        self.seed_path = self.tmp_dir / "catalog_seed.json"
        self.seed_path.write_text(json.dumps(SEED_ITEMS), encoding="utf-8")
        self.db_path = self.tmp_dir / "test_trade.db"

        for name, value in (("CATALOG_SEED_PATH", self.seed_path),
                            ("DATABASE_PATH", str(self.db_path))):
            patcher = mock.patch.object(db, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

        conn = await aiosqlite.connect(str(self.db_path))
        conn.row_factory = aiosqlite.Row
        await conn.executescript(db.SCHEMA)
        await conn.commit()
        self.raw = conn
        self.spy = SpyConnection(conn)
        db._db = self.spy

        async def cleanup():
            db._db = None
            await conn.close()
        self.addAsyncCleanup(cleanup)

    async def _count(self, table):
        row = await (await self.raw.execute(f"SELECT COUNT(*) AS n FROM {table}")).fetchone()
        return row["n"]

    async def test_seed_inserts_one_row_per_entry_with_matching_fields(self):
        await db._load_seed_if_empty()

        self.assertEqual(await self._count("catalog_items"), len(SEED_ITEMS))

        row = await (await self.raw.execute(
            "SELECT box_price, website_link, source_file FROM catalog_items "
            "WHERE ip = ? AND faction = ? AND item_name = ?",
            ("IP-A", "Fac1", "Box One"),
        )).fetchone()
        self.assertEqual(row["box_price"], 25.0)
        self.assertEqual(row["website_link"], "https://example.test/one")
        self.assertEqual(row["source_file"], "seed.json")

    async def test_overlay_rows_link_to_correct_catalog_ids(self):
        await db._load_seed_if_empty()

        rows = await (await self.raw.execute(
            "SELECT c.item_name, o.models_per_box FROM catalog_overlay o "
            "JOIN catalog_items c ON c.id = o.catalog_item_id ORDER BY c.item_name"
        )).fetchall()
        self.assertEqual(
            [(r["item_name"], r["models_per_box"]) for r in rows],
            [("Box One", 5), ("Box Three", 10)],
        )

    async def test_second_seed_call_inserts_nothing(self):
        await db._load_seed_if_empty()
        before = await self._count("catalog_items")

        await db._load_seed_if_empty()

        self.assertEqual(await self._count("catalog_items"), before)
        self.assertEqual(await self._count("catalog_overlay"), 2)

    async def test_seed_uses_batched_writes_not_one_per_item(self):
        await db._load_seed_if_empty()

        # One executemany for catalog_items and one for catalog_overlay,
        # regardless of how many items the seed file has.
        self.assertEqual(self.spy.write_calls, 2)

    async def test_seed_runs_against_temp_database_only(self):
        resolved = Path(db.DATABASE_PATH).resolve()
        self.assertTrue(
            str(resolved).startswith(str(Path(self._tmp.name).resolve())),
            f"{resolved} is not under the temp directory",
        )


    async def test_second_seed_call_issues_no_writes(self):
        # Mutant guarded: removing the empty-table check would re-run the INSERTs on every start.
        await db._load_seed_if_empty()
        self.spy.write_calls = 0

        await db._load_seed_if_empty()

        self.assertEqual(self.spy.write_calls, 0)
        self.assertEqual(await self._count("catalog_items"), len(SEED_ITEMS))

    async def test_batched_write_count_does_not_grow_with_seed_size(self):
        # Mutant guarded: a per-row awaited INSERT loop issues one write per item, so with 40 items
        # it would issue 40+ writes. The batched code issues exactly one catalog and one overlay write.
        big_seed = [
            {
                "ip": "IP-BIG", "faction": "FacBig", "item_name": f"Item {i:02d}",
                "box_price": 1.0 + i, "website_link": None, "image_url": None,
                "source_file": "seed.json", "models_per_box": 3,
            }
            for i in range(40)
        ]
        self.seed_path.write_text(json.dumps(big_seed), encoding="utf-8")

        await db._load_seed_if_empty()

        self.assertEqual(self.spy.write_calls, 2)
        self.assertEqual(await self._count("catalog_items"), 40)
        self.assertEqual(await self._count("catalog_overlay"), 40)

    async def test_overlay_ids_point_at_catalog_row_with_same_name(self):
        # Mutant guarded: taking overlay ids from the wrong catalog row (or an offset) links the
        # models_per_box value to a different box. Checks the stored id, not a joined name.
        await db._load_seed_if_empty()

        id_by_name = {}
        for r in await (await self.raw.execute("SELECT id, item_name FROM catalog_items")).fetchall():
            id_by_name[r["item_name"]] = r["id"]

        overlay = await (await self.raw.execute(
            "SELECT catalog_item_id, models_per_box FROM catalog_overlay"
        )).fetchall()
        self.assertEqual(
            sorted((r["catalog_item_id"], r["models_per_box"]) for r in overlay),
            sorted([(id_by_name["Box One"], 5), (id_by_name["Box Three"], 10)]),
        )
        self.assertNotIn(id_by_name["Box Two"], [r["catalog_item_id"] for r in overlay])


if __name__ == "__main__":
    unittest.main()
