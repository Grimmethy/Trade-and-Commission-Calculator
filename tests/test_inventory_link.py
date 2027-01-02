"""GET /api/inventory/status logs one WARNING when the upstream inventory plugin returns an HTTPException.

unittest.TestCase (pytest runs these too) because the repo does not declare pytest. The inventory plugin is never
contacted: app.routers.inventory_link._get is replaced by a function that raises HTTPException(503, "down")."""
import importlib
import os
import tempfile
import unittest
from unittest import mock

from fastapi import HTTPException
from fastapi.testclient import TestClient

import app.db as db
from app.routers import inventory_link


def _client(mode):
    with mock.patch.dict(os.environ, {"TRADE_MODE": mode}):
        import app.mode, app.main
        importlib.reload(app.mode)
        importlib.reload(app.main)
        return TestClient(app.main.app)


class InventoryStatusUpstreamWarningTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old = db.DATABASE_PATH
        db.DATABASE_PATH = f"{self._tmp.name}/t.db"

    def tearDown(self):
        db.DATABASE_PATH = self._old
        self._tmp.cleanup()

    def test_upstream_http_exception_returns_ok_false_and_logs_one_warning(self):
        def boom(*args, **kwargs):
            raise HTTPException(status_code=503, detail="down")

        with mock.patch.object(inventory_link, "_get", boom):
            with _client("private") as c:
                with self.assertLogs("app.routers.inventory_link", level="WARNING") as logs:
                    r = c.get("/api/inventory/status")

        self.assertEqual(r.json(), {"ok": False, "error": "down"})
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(logs.records[0].getMessage(), "inventory status: upstream returned 503: down")


if __name__ == "__main__":
    unittest.main()
