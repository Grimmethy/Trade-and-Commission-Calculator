"""Tests for load_pinned_links() failure logging in app/pinned.py.

unittest.TestCase (the repo convention; the review pipeline runs python -m unittest).
PATH is set through PINNED_LINKS_PATH under a temp directory, so the real
data/pinned-links.json is never read."""
import json
import logging
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.pinned import load_pinned_links

LOGGER = "app.pinned"


class LoadPinnedLinksLoggingTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "pinned.json"
        env = mock.patch.dict(os.environ, {"PINNED_LINKS_PATH": str(self.path)})
        env.start()
        self.addCleanup(env.stop)

    def test_missing_file_returns_empty_list_without_warning(self):
        self.assertFalse(self.path.exists())
        with self.assertNoLogs(LOGGER, level="WARNING"):
            self.assertEqual(load_pinned_links(), [])

    def test_invalid_json_returns_empty_list_and_one_warning_naming_path(self):
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            self.assertEqual(load_pinned_links(), [])
        self.assertEqual(len(cm.records), 1)
        self.assertEqual(cm.records[0].levelno, logging.WARNING)
        message = cm.output[0]
        self.assertIn(str(self.path), message)
        self.assertIn("JSONDecodeError", message)

    def test_json_object_instead_of_list_returns_empty_list_with_warning(self):
        self.path.write_text(json.dumps({"a": 1}), encoding="utf-8")
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            self.assertEqual(load_pinned_links(), [])
        self.assertEqual(len(cm.records), 1)
        self.assertIn(str(self.path), cm.output[0])

    def test_valid_list_is_returned_from_configured_path(self):
        links = [{"label": "Spring", "href": "/commissions/abc"}]
        self.path.write_text(json.dumps(links), encoding="utf-8")
        with self.assertNoLogs(LOGGER, level="WARNING"):
            self.assertEqual(load_pinned_links(), links)

    def test_empty_file_returns_empty_list_and_one_warning_naming_path(self):
        self.path.write_text("", encoding="utf-8")
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            self.assertEqual(load_pinned_links(), [])
        self.assertEqual(len(cm.records), 1)
        self.assertEqual(cm.records[0].levelno, logging.WARNING)
        self.assertIn(str(self.path), cm.output[0])

    def test_warning_never_includes_file_contents(self):
        sentinel = "SENTINEL-PINNED-CONTENT-7f3a"
        self.path.write_text('{"label": "' + sentinel + '", ', encoding="utf-8")
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            self.assertEqual(load_pinned_links(), [])
        self.assertTrue(cm.output)
        for line in cm.output:
            self.assertNotIn(sentinel, line)


if __name__ == "__main__":
    unittest.main()
