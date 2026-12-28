"""_unique_code_for_slug: lowest free base-N, own row excluded, one query per lookup, LIKE wildcards escaped.

Written as unittest.TestCase because the review pipeline runs Python tests with `python -m unittest`."""
import tempfile
import unittest

import app.db as db
from app import rooms


class _CountingConn:
    """Wraps the real aiosqlite connection and counts execute() calls."""

    def __init__(self, conn):
        self._conn = conn
        self.calls = 0

    async def execute(self, *args, **kwargs):
        self.calls += 1
        return await self._conn.execute(*args, **kwargs)


class UniqueCodeForSlugTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_path = db.DATABASE_PATH
        db.DATABASE_PATH = f"{self._tmp.name}/t.db"
        await db.init_db()
        self.conn = db._db
        self.r1 = await rooms.create_room()
        self.r2 = await rooms.create_room()

    async def asyncTearDown(self):
        await db._db.close()
        db._db = None
        db.DATABASE_PATH = self._old_path
        self._tmp.cleanup()

    async def _set_code(self, room_id, code):
        await self.conn.execute("UPDATE rooms SET code = ? WHERE id = ?", (code, room_id))
        await self.conn.commit()

    async def test_free_base_slug_is_returned(self):
        await self._set_code(self.r1.id, "other")
        result = await rooms._unique_code_for_slug(self.conn, "trade", self.r2.id)
        self.assertEqual(result, "trade")

    async def test_taken_base_returns_dash_two(self):
        await self._set_code(self.r1.id, "trade")
        result = await rooms._unique_code_for_slug(self.conn, "trade", self.r2.id)
        self.assertEqual(result, "trade-2")

    async def test_base_and_dash_two_taken_returns_dash_three(self):
        await self._set_code(self.r1.id, "trade")
        await self._set_code(self.r2.id, "trade-2")
        third = await rooms.create_room()
        result = await rooms._unique_code_for_slug(self.conn, "trade", third.id)
        self.assertEqual(result, "trade-3")

    async def test_gap_is_filled_with_lowest_free_suffix(self):
        await self._set_code(self.r1.id, "trade")
        await self._set_code(self.r2.id, "trade-3")
        third = await rooms.create_room()
        result = await rooms._unique_code_for_slug(self.conn, "trade", third.id)
        self.assertEqual(result, "trade-2")

    async def test_own_row_is_excluded(self):
        await self._set_code(self.r1.id, "trade")
        result = await rooms._unique_code_for_slug(self.conn, "trade", self.r1.id)
        self.assertEqual(result, "trade")

    async def test_one_query_regardless_of_taken_suffixes(self):
        await self._set_code(self.r1.id, "trade")
        await self._set_code(self.r2.id, "trade-2")
        third = await rooms.create_room()
        await self._set_code(third.id, "trade-3")
        probe = await rooms.create_room()
        counting = _CountingConn(self.conn)
        result = await rooms._unique_code_for_slug(counting, "trade", probe.id)
        self.assertEqual(result, "trade-4")
        self.assertEqual(counting.calls, 1)

    async def test_underscore_in_slug_does_not_match_unrelated_code(self):
        await self._set_code(self.r1.id, "axb")
        result = await rooms._unique_code_for_slug(self.conn, "a_b", self.r2.id)
        self.assertEqual(result, "a_b")

    async def test_percent_in_slug_does_not_match_unrelated_code(self):
        await self._set_code(self.r1.id, "abc")
        result = await rooms._unique_code_for_slug(self.conn, "a%", self.r2.id)
        self.assertEqual(result, "a%")

    async def test_escaped_slug_still_collides_with_its_own_suffixes(self):
        await self._set_code(self.r1.id, "a_b")
        await self._set_code(self.r2.id, "a_b-2")
        third = await rooms.create_room()
        result = await rooms._unique_code_for_slug(self.conn, "a_b", third.id)
        self.assertEqual(result, "a_b-3")


if __name__ == "__main__":
    unittest.main()
