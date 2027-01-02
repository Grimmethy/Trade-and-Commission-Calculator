"""Silent-catch behaviour of load_pinned_links() in app/pinned.py.

A missing file is the normal first-run state and must return [] with no WARNING.
A corrupt file must return [] with exactly one WARNING.
PINNED_LINKS_PATH points at a temp directory so data/pinned-links.json is never read."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.pinned import load_pinned_links

LOGGER = "app.pinned"


class PinnedLinksSilentCatchTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = Path(self._tmp.name) / "pinned-links.json"
        env = mock.patch.dict(os.environ, {"PINNED_LINKS_PATH": str(self.path)})
        env.start()
        self.addCleanup(env.stop)

    def test_missing_file_returns_empty_list_without_warning(self):
        self.assertFalse(self.path.exists())
        with self.assertNoLogs(LOGGER, level="WARNING"):
            self.assertEqual(load_pinned_links(), [])

    def test_corrupt_file_returns_empty_list_with_one_warning(self):
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            self.assertEqual(load_pinned_links(), [])
        self.assertEqual(len(cm.records), 1)


if __name__ == "__main__":
    unittest.main()
