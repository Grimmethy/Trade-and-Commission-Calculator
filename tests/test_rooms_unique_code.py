"""_unique_code_for_slug must be bounded: when every candidate is taken it raises
RuntimeError after MAX_SLUG_ATTEMPTS probes instead of looping forever.

Written as unittest.IsolatedAsyncioTestCase (same as the other rooms tests). A fake db
is used so no real database is touched, and a hard call cap makes an unbounded loop
fail fast rather than hang.
"""
import unittest

from app import rooms

CALL_CAP = 1000  # far above MAX_SLUG_ATTEMPTS; exceeding it means the loop is unbounded


class _FakeCursor:
    def __init__(self, row):
        self._row = row

    async def fetchone(self):
        return self._row


class _FakeDb:
    """Reports a candidate code as taken if it is in `taken`, or every code if taken is None."""

    def __init__(self, taken):
        self.taken = taken
        self.calls = 0

    async def execute(self, sql, params):
        self.calls += 1
        if self.calls > CALL_CAP:
            raise AssertionError("_unique_code_for_slug did not terminate")
        candidate = params[0]
        is_taken = self.taken is None or candidate in self.taken
        return _FakeCursor({"id": 1} if is_taken else None)


class UniqueCodeForSlugTests(unittest.IsolatedAsyncioTestCase):
    async def test_all_candidates_taken_raises_after_max_attempts(self):
        db = _FakeDb(taken=None)
        with self.assertRaises(RuntimeError) as ctx:
            await rooms._unique_code_for_slug(db, "trade", 1)
        self.assertEqual(db.calls, rooms.MAX_SLUG_ATTEMPTS)
        self.assertIn("trade", str(ctx.exception))
        self.assertIn(str(rooms.MAX_SLUG_ATTEMPTS), str(ctx.exception))

    async def test_free_base_slug_returned_unchanged(self):
        db = _FakeDb(taken=set())
        result = await rooms._unique_code_for_slug(db, "trade", 1)
        self.assertEqual(result, "trade")
        self.assertEqual(db.calls, 1)

    async def test_taken_base_returns_suffix_two(self):
        db = _FakeDb(taken={"trade"})
        result = await rooms._unique_code_for_slug(db, "trade", 1)
        self.assertEqual(result, "trade-2")
        self.assertEqual(db.calls, 2)


if __name__ == "__main__":
    unittest.main()
