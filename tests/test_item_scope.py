"""Cross-room and commission-item scope: a trade-room socket must not be able to
touch items that live in another room or in a commission.

unittest.TestCase (pytest runs these too) because the review pipeline's executed
verification uses python -m unittest.

The rooms.py item helpers (get_item, edit_item, remove_item) scope every query
to `room_id` and exclude rows where `commission_id IS NOT NULL`; commission
items are managed through app.commissions and never flow through the trade
websocket. These tests pin that invariant in place so a future refactor does
not silently widen the scope.
"""
import tempfile
import unittest

from fastapi.testclient import TestClient

import app.db as db
from app import commissions, rooms
from app.main import app as fastapi_app


class _Base(unittest.IsolatedAsyncioTestCase):
    """Shared DB lifecycle: temp sqlite, torn down after the test."""

    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old = db.DATABASE_PATH
        db.DATABASE_PATH = f"{self._tmp.name}/t.db"
        await db.init_db()

    async def asyncTearDown(self):
        # Leave db._db alive so sibling tests in this process can still read
        # the same temp DB; only restore the path and nuke the temp dir.
        db.DATABASE_PATH = self._old
        self._tmp.cleanup()

    async def _make_room_with_item(self, side="A", name="Widget", qty=2, price=10.0):
        """Helper: build a room, drop a trade item into it, return (room, item_id)."""
        room = await rooms.create_room()
        item_id = await rooms.add_item(
            room_id=room.id,
            side=side,
            name=name,
            qty=qty,
            unit_price=price,
            source="manual",
        )
        return room, item_id

    async def _make_commission_with_item(self, side="A", name="Paint", qty=1, price=25.0):
        """Helper: build a commission, drop an item into it, return (commission, item_id)."""
        commission = await commissions.create_commission(painter_name="Test")
        item_id = await commissions.add_commission_item(
            commission_id=commission.id,
            side=side,
            name=name,
            qty=qty,
            unit_price=price,
            source="manual",
        )
        return commission, item_id

    def _ws_client(self):
        return TestClient(fastapi_app)


class CrossRoomWebSocketTests(_Base):
    """A socket attached to room A must not be able to reach room B's items."""

    async def test_edit_item_from_room_a_with_room_b_id_returns_item_not_found(self):
        room_a, item_a = await self._make_room_with_item(name="A-thing")
        room_b, item_b = await self._make_room_with_item(name="B-thing")

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room_a.code}") as ws:
                ws.receive_json()  # initial full_state
                # Send a valid condition without unit_price to force the
                # Item-not-found validation path inside _handle_edit_item.
                ws.send_json({"type": "edit_item", "payload": {"item_id": item_b, "condition": "assembled"}})
                err = ws.receive_json()

        self.assertEqual(err["type"], "error")
        self.assertEqual(err["payload"]["message"], "Item not found")

        # Room B's item is untouched.
        await db.init_db()
        after = await rooms.get_item(item_b, room_b.id)
        self.assertIsNotNone(after)
        self.assertEqual(after["qty"], 2)
        self.assertEqual(after["name"], "B-thing")

    async def test_remove_item_from_room_a_with_room_b_id_returns_item_not_found(self):
        room_a, item_a = await self._make_room_with_item(name="A-thing")
        room_b, item_b = await self._make_room_with_item(name="B-thing")

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room_a.code}") as ws:
                ws.receive_json()  # initial full_state
                ws.send_json({"type": "remove_item", "payload": {"item_id": item_b}})
                err = ws.receive_json()

        self.assertEqual(err["type"], "error")
        self.assertEqual(err["payload"]["message"], "Item not found")

        # Room B's item still exists.
        await db.init_db()
        after = await rooms.get_item(item_b, room_b.id)
        self.assertIsNotNone(after)
        self.assertEqual(after["name"], "B-thing")

    async def test_edit_item_from_room_a_with_commission_item_id_returns_item_not_found(self):
        room_a, item_a = await self._make_room_with_item(name="A-thing")
        _commission, item_c = await self._make_commission_with_item(name="Paint")

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room_a.code}") as ws:
                ws.receive_json()  # initial full_state
                ws.send_json({"type": "edit_item", "payload": {"item_id": item_c, "condition": "assembled"}})
                err = ws.receive_json()

        self.assertEqual(err["type"], "error")
        self.assertEqual(err["payload"]["message"], "Item not found")

        # Commission item is untouched: commission_id still set, qty unchanged.
        await db.init_db()
        row = await (await db.get_db().execute(
            "SELECT commission_id, qty FROM items WHERE id = ?", (item_c,)
        )).fetchone()
        self.assertIsNotNone(row)
        self.assertIsNotNone(row["commission_id"])
        self.assertEqual(row["qty"], 1)

    async def test_remove_item_from_room_a_with_commission_item_id_returns_item_not_found(self):
        room_a, item_a = await self._make_room_with_item(name="A-thing")
        _commission, item_c = await self._make_commission_with_item(name="Paint")

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room_a.code}") as ws:
                ws.receive_json()  # initial full_state
                ws.send_json({"type": "remove_item", "payload": {"item_id": item_c}})
                err = ws.receive_json()

        self.assertEqual(err["type"], "error")
        self.assertEqual(err["payload"]["message"], "Item not found")

        # Commission item still exists in the DB.
        await db.init_db()
        row = await (await db.get_db().execute(
            "SELECT id, commission_id FROM items WHERE id = ?", (item_c,)
        )).fetchone()
        self.assertIsNotNone(row)
        self.assertIsNotNone(row["commission_id"])


class InRoomWebSocketTests(_Base):
    """Normal edit/remove within the socket's own room must still succeed."""

    async def test_edit_own_item_succeeds(self):
        room, item_id = await self._make_room_with_item(name="Widget", qty=2, price=10.0)

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room.code}") as ws:
                ws.receive_json()  # initial full_state
                ws.send_json({"type": "edit_item", "payload": {"item_id": item_id, "qty": 5, "name": "Gadget"}})
                msg = ws.receive_json()

        # Reinitialize DB since TestClient may have closed the connection.
        await db.init_db()
        updated = await rooms.get_item(item_id, room.id)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["qty"], 5)
        self.assertEqual(updated["name"], "Gadget")

    async def test_remove_own_item_succeeds(self):
        room, item_id = await self._make_room_with_item(name="Widget")

        with self._ws_client() as c:
            with c.websocket_connect(f"/ws/{room.code}") as ws:
                ws.receive_json()  # initial full_state
                ws.send_json({"type": "remove_item", "payload": {"item_id": item_id}})
                msg = ws.receive_json()

        await db.init_db()
        after = await rooms.get_item(item_id, room.id)
        self.assertIsNone(after)


if __name__ == "__main__":
    unittest.main()
