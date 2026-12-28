"""Regression: _get and its callers turn any OSError from the inventory plugin into HTTPException 502.

unittest.TestCase. urllib.request.urlopen is mocked, so no socket is opened."""
import unittest
import urllib.error
from unittest import mock

from fastapi import HTTPException

from app.routers import inventory_link


class _Resp:
    def __init__(self, exc):
        self._exc = exc

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        raise self._exc


class InventoryGetErrorTests(unittest.TestCase):
    def _get_raising_on_read(self, exc):
        with mock.patch.object(inventory_link.urllib.request, "urlopen", return_value=_Resp(exc)):
            return inventory_link._get("/api/items")

    def test_connection_reset_during_read_is_502(self):
        with self.assertRaises(HTTPException) as cm:
            self._get_raising_on_read(ConnectionResetError("reset"))
        self.assertEqual(cm.exception.status_code, 502)

    def test_url_error_and_timeout_are_still_502(self):
        for exc in (urllib.error.URLError("refused"), TimeoutError("slow")):
            with self.subTest(exc=type(exc).__name__):
                with self.assertRaises(HTTPException) as cm:
                    self._get_raising_on_read(exc)
                self.assertEqual(cm.exception.status_code, 502)

    def test_invalid_json_body_is_502(self):
        body = mock.MagicMock()
        body.read.return_value = b"<html>not json"
        ctx = mock.MagicMock()
        ctx.__enter__.return_value = body
        with mock.patch.object(inventory_link.urllib.request, "urlopen", return_value=ctx):
            with self.assertRaises(HTTPException) as cm:
                inventory_link._get("/api/items")
        self.assertEqual(cm.exception.status_code, 502)

    def test_search_stock_and_lookup_stock_raise_502_on_connection_error(self):
        with mock.patch.object(inventory_link.urllib.request, "urlopen", side_effect=ConnectionError("down")):
            with self.assertRaises(HTTPException) as cm:
                inventory_link.search_stock("x", "any", 5)
            self.assertEqual(cm.exception.status_code, 502)
            with self.assertRaises(HTTPException) as cm:
                inventory_link.lookup_stock("X")
            self.assertEqual(cm.exception.status_code, 502)


if __name__ == "__main__":
    unittest.main()
