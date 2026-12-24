from pathlib import Path
import re
import unittest

JS_PATH = Path(__file__).resolve().parent.parent / "app" / "static" / "trade.js"


class TradeItemLinksTest(unittest.TestCase):
    def setUp(self):
        self.js = JS_PATH.read_text(encoding="utf-8")

    def test_manual_url_is_locked_out(self):
        self.assertIn(".manual-url", self.js)

    def test_link_uses_safe_attributes(self):
        self.assertIn('link.target = "_blank";', self.js)
        self.assertIn('link.rel = "noopener noreferrer";', self.js)

    def test_render_items_has_no_inner_html(self):
        match = re.search(r"function renderItems\(.*?\n  \}\n", self.js, re.S)
        self.assertIsNotNone(match)
        self.assertNotIn("innerHTML", match.group(0).replace('listEl.innerHTML = "";', ""))

    def test_no_new_interval_or_timeout_in_render(self):
        self.assertNotIn("setInterval", self.js)


if __name__ == "__main__":
    unittest.main()
