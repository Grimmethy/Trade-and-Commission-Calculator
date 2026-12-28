"""add_item() must insert a full 13-field row into a real (temporary) SQLite database.

Uses unittest.IsolatedAsyncioTestCase like the other modules in tests/. The live
database file is never touched: DATABASE_PATH is patched to a temp file.
"""
import os
import tempfile
import unittest
from unittest import mock

from app import db
from app import rooms


class AddItemInsertTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._patch = mock.patch("app.db.DATABASE_PATH", os.path.join(self._tmp.name, "test.db"))
        self._patch.start()
        await db.init_db()

    async def asyncTearDown(self):
        await db.close_db()
        self._patch.stop()
        self._tmp.cleanup()

    async def test_add_item_with_all_13_fields_inserts_one_row(self):
        room = await rooms.create_room()
        item_id = await rooms.add_item(
            room_id=room.id,
            side="A",
            name="Test Item",
            qty=2,
            unit_price=3.5,
            source="manual",
            catalog_item_id=None,
            box_price=10.0,
            models_per_box=5,
            condition="assembled",
            inventory_code="INV-1",
            inventory_stock=7,
            source_url="https://example.com/item",
        )
        self.assertIsInstance(item_id, int)
        cursor = await db.get_db().execute(
            "SELECT room_id, name, qty, unit_price, condition, inventory_code, inventory_stock, source_url "
            "FROM items WHERE id = ?",
            (item_id,),
        )
        row = await cursor.fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["room_id"], room.id)
        self.assertEqual(row["name"], "Test Item")
        self.assertEqual(row["qty"], 2)
        self.assertEqual(row["condition"], "assembled")
        self.assertEqual(row["inventory_code"], "INV-1")
        self.assertEqual(row["inventory_stock"], 7)
        self.assertEqual(row["source_url"], "https://example.com/item")


if __name__ == "__main__":
    unittest.main()
