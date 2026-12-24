'''Empty rooms are pruned seven days after they last became empty; rooms with items are never pruned.'''
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

import app.db as db
from app import room_prune, rooms

START = datetime(2026, 12, 1, tzinfo=timezone.utc)


class RoomPruneTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_path = db.DATABASE_PATH
        db.DATABASE_PATH = f'{self._tmp.name}/t.db'
        await db.init_db()
        self.conn = db.get_db()

    async def asyncTearDown(self):
        await db._db.close()
        db._db = None
        db.DATABASE_PATH = self._old_path
        self._tmp.cleanup()

    async def _set_empty_since(self, room_id, when):
        await room_prune.clear_marker(self.conn, room_id)
        await room_prune.mark_empty(self.conn, room_id, when)
        await self.conn.commit()

    async def _exists(self, room_id):
        row = await (await self.conn.execute('SELECT id FROM rooms WHERE id = ?', (room_id,))).fetchone()
        return row is not None

    async def _add_item(self, room_id):
        return await rooms.add_item(room_id, 'A', 'Widget', 1, 1.0, 'manual')

    async def test_empty_room_is_deleted_after_seven_days_and_logged(self):
        room = await rooms.create_room()
        await self._set_empty_since(room.id, START)
        with self.assertLogs('app.room_prune', level='INFO') as logs:
            deleted = await room_prune.prune_expired(self.conn, START + timedelta(days=7))
        self.assertEqual(deleted, [room.id])
        self.assertFalse(await self._exists(room.id))
        self.assertTrue(any(f'pruned empty room {room.id}' in line for line in logs.output))

    async def test_empty_room_is_kept_at_six_days(self):
        room = await rooms.create_room()
        await self._set_empty_since(room.id, START)
        deleted = await room_prune.prune_expired(self.conn, START + timedelta(days=6))
        self.assertEqual(deleted, [])
        self.assertTrue(await self._exists(room.id))

    async def test_room_with_an_item_is_never_deleted(self):
        room = await rooms.create_room()
        await self._add_item(room.id)
        await self._set_empty_since(room.id, START)  # stale marker on a room that has an item
        deleted = await room_prune.prune_expired(self.conn, START + timedelta(days=30))
        self.assertEqual(deleted, [])
        self.assertTrue(await self._exists(room.id))

    async def test_item_added_after_marker_clears_it_and_room_is_kept(self):
        room = await rooms.create_room()
        await self._set_empty_since(room.id, START)
        await self._add_item(room.id)
        deleted = await room_prune.prune_expired(self.conn, START + timedelta(days=30))
        self.assertEqual(deleted, [])
        self.assertTrue(await self._exists(room.id))

    async def test_removing_last_item_starts_the_seven_day_clock(self):
        room = await rooms.create_room()
        item_id = await self._add_item(room.id)
        await rooms.remove_item(item_id)
        removed_at = datetime.now(timezone.utc)
        self.assertEqual(await room_prune.prune_expired(self.conn, removed_at + timedelta(days=6)), [])
        self.assertTrue(await self._exists(room.id))
        self.assertEqual(await room_prune.prune_expired(self.conn, removed_at + timedelta(days=8)), [room.id])
        self.assertFalse(await self._exists(room.id))

    async def test_forced_log_failure_rolls_back_and_keeps_room(self):
        room = await rooms.create_room()
        await self._set_empty_since(room.id, START)
        with mock.patch.object(room_prune.logger, 'info', side_effect=OSError('log disk full')):
            deleted = await room_prune.prune_expired(self.conn, START + timedelta(days=7))
        self.assertEqual(deleted, [])
        self.assertTrue(await self._exists(room.id))

    def test_module_has_no_timer_or_sleep(self):
        source = Path(room_prune.__file__).read_text()
        for token in ('setInterval', 'threading.Timer', 'time.sleep', 'while True'):
            self.assertNotIn(token, source)


if __name__ == '__main__':
    unittest.main()
