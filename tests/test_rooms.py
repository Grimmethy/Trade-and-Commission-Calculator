"""Characterization tests for create_room()'s room-code retry loop (app/rooms.py).

Uses a fake database so each insert attempt is recorded directly. Written as
unittest.IsolatedAsyncioTestCase to match the other test modules in tests/.
"""
import sqlite3
import unittest
from unittest import mock

from app import rooms
from app.models import Room

TAKEN_CODE = "aaaaa"
FRESH_CODE = "bbbbb"


def _chars(*codes: str) -> list[str]:
    # create_room draws each code as 5 secrets.choice() calls, one character at a time.
    return [c for code in codes for c in code]


class FakeCursor:
    def __init__(self, lastrowid: int):
        self.lastrowid = lastrowid


class FakeDb:
    """Records every INSERT attempt. Codes in `taken` raise a UNIQUE collision.
    If `always_raise` is set, every execute raises it instead."""

    def __init__(self, taken=(), always_raise=None):
        self.taken = set(taken)
        self.always_raise = always_raise
        self.attempts: list[str] = []
        self.commits = 0
        self.rollbacks = 0

    async def execute(self, sql, params):
        code = params[0]
        self.attempts.append(code)
        if self.always_raise is not None:
            raise self.always_raise
        if code in self.taken:
            raise sqlite3.IntegrityError("UNIQUE constraint failed: rooms.code")
        return FakeCursor(lastrowid=len(self.attempts))

    async def commit(self):
        self.commits += 1

    async def rollback(self):
        self.rollbacks += 1


class CreateRoomAttemptTests(unittest.IsolatedAsyncioTestCase):
    async def test_first_insert_succeeds_after_exactly_one_attempt(self):
        fake = FakeDb()
        with mock.patch("app.rooms.get_db", return_value=fake), \
                mock.patch("app.rooms.secrets.choice", side_effect=_chars(FRESH_CODE)):
            result = await rooms.create_room()
        self.assertIsInstance(result, Room)
        self.assertEqual(result.code, FRESH_CODE)
        self.assertEqual(fake.attempts, [FRESH_CODE])
        self.assertEqual(fake.commits, 1)

    async def test_collision_then_success_makes_two_attempts_in_order(self):
        fake = FakeDb(taken={TAKEN_CODE})
        with mock.patch("app.rooms.get_db", return_value=fake), \
                mock.patch("app.rooms.secrets.choice", side_effect=_chars(TAKEN_CODE, FRESH_CODE)):
            result = await rooms.create_room()
        self.assertEqual(result.code, FRESH_CODE)
        # Second attempt is only made after the first has failed, so order is strict.
        self.assertEqual(fake.attempts, [TAKEN_CODE, FRESH_CODE])
        self.assertEqual(fake.rollbacks, 1)

    async def test_all_ten_collisions_raise_after_exactly_ten_attempts(self):
        fake = FakeDb(taken={TAKEN_CODE})
        with mock.patch("app.rooms.get_db", return_value=fake), \
                mock.patch("app.rooms.secrets.choice", side_effect=_chars(*([TAKEN_CODE] * 10))):
            with self.assertRaises(RuntimeError):
                await rooms.create_room()
        self.assertEqual(fake.attempts, [TAKEN_CODE] * 10)

    async def test_non_collision_db_error_propagates_without_retry(self):
        error = sqlite3.IntegrityError("NOT NULL constraint failed: rooms.code")
        fake = FakeDb(always_raise=error)
        with mock.patch("app.rooms.get_db", return_value=fake), \
                mock.patch("app.rooms.secrets.choice", side_effect=_chars(FRESH_CODE)):
            with self.assertRaises(sqlite3.IntegrityError) as ctx:
                await rooms.create_room()
        self.assertIs(ctx.exception, error)
        self.assertEqual(len(fake.attempts), 1)
        self.assertEqual(fake.rollbacks, 1)


if __name__ == "__main__":
    unittest.main()
