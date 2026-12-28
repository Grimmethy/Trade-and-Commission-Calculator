"""WebSocket add_item: a manual add-item message through /ws/{room_code} adds a line to the room
and the server broadcasts back a full_state that contains it.

Uses the temporary database pattern from tests/test_ws_reconnect.py; the live database is never touched.
unittest.TestCase so `python -m unittest` runs it."""
import tempfile
import unittest

from fastapi.testclient import TestClient

import app.db as db
from app.main import app as fastapi_app


class WsAddItemRouteTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old = db.DATABASE_PATH
        db.DATABASE_PATH = f"{self._tmp.name}/t.db"

    def tearDown(self):
        db.DATABASE_PATH = self._old
        self._tmp.cleanup()

    def test_add_item_message_adds_line_and_broadcasts_it(self):
        with TestClient(fastapi_app) as c:
            r = c.post("/rooms", follow_redirects=False)
            self.assertEqual(r.status_code, 303)
            code = r.headers["location"].rsplit("/", 1)[-1]

            with c.websocket_connect(f"/ws/{code}") as ws:
                initial = ws.receive_json()
                self.assertEqual(initial["type"], "full_state")
                self.assertEqual(initial["payload"]["items"], [])

                ws.send_json({
                    "type": "add_item",
                    "payload": {
                        "side": "A",
                        "name": "Route Test Item",
                        "qty": 2,
                        "unit_price": 4.0,
                        "source": "manual",
                    },
                })
                broadcast = ws.receive_json()

            self.assertEqual(broadcast["type"], "full_state")
            items = broadcast["payload"]["items"]
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["name"], "Route Test Item")
            self.assertEqual(items[0]["qty"], 2)


if __name__ == "__main__":
    unittest.main()
