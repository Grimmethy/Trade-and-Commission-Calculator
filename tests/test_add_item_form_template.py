"""Structural checks for the manual-item form template.

Reads app/templates/add_item_form.html as text, parses it with html.parser,
and imports no app code. Starts no server, model or queue.
"""
import html.parser
import pathlib
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = REPO_ROOT / "app" / "templates" / "add_item_form.html"

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "source", "track", "wbr",
}


class _Collector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = []
        self._stack = []  # one bool per open non-void tag: is it .manual-fields?
        self._fields_depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        is_fields = tag == "div" and "manual-fields" in classes
        self.elements.append({
            "tag": tag,
            "attrs": a,
            "classes": classes,
            "in_fields": self._fields_depth > 0 or is_fields,
            "index": len(self.elements),
        })
        if tag in VOID_TAGS:
            return
        self._stack.append(is_fields)
        if is_fields:
            self._fields_depth += 1

    def handle_endtag(self, tag):
        if tag in VOID_TAGS:
            return
        if not self._stack:
            return
        if self._stack.pop():
            self._fields_depth -= 1


def _parse():
    collector = _Collector()
    collector.feed(TEMPLATE.read_text(encoding="utf-8"))
    return collector.elements


def _find(elements, cls):
    matches = [e for e in elements if cls in e["classes"]]
    return matches[0] if matches else None


class AddItemFormTemplateTest(unittest.TestCase):
    def setUp(self):
        self.elements = _parse()

    def test_manual_url_input_inside_manual_fields(self):
        url = _find(self.elements, "manual-url")
        self.assertIsNotNone(url, "no element with class manual-url")
        self.assertEqual(url["tag"], "input")
        self.assertTrue(url["in_fields"], "manual-url is not inside .manual-fields")

    def test_manual_url_has_source_url_name(self):
        url = _find(self.elements, "manual-url")
        self.assertIsNotNone(url, "no element with class manual-url")
        self.assertEqual(url["attrs"].get("name"), "source_url")

    def test_manual_url_comes_after_manual_name(self):
        name = _find(self.elements, "manual-name")
        url = _find(self.elements, "manual-url")
        self.assertIsNotNone(name, "no element with class manual-name")
        self.assertIsNotNone(url, "no element with class manual-url")
        self.assertTrue(name["in_fields"])
        self.assertLess(name["index"], url["index"])

    def test_error_slot_is_hidden_inside_manual_fields(self):
        slot = _find(self.elements, "manual-url-error")
        self.assertIsNotNone(slot, "no element with class manual-url-error")
        self.assertTrue(slot["in_fields"], "error slot is not inside .manual-fields")
        self.assertIn("hidden", slot["attrs"], "error slot must carry the hidden attribute")

    def test_error_slot_id_matches_aria_describedby(self):
        url = _find(self.elements, "manual-url")
        slot = _find(self.elements, "manual-url-error")
        self.assertIsNotNone(url, "no element with class manual-url")
        self.assertIsNotNone(slot, "no element with class manual-url-error")
        self.assertTrue(slot["attrs"].get("id"))
        self.assertEqual(url["attrs"].get("aria-describedby"), slot["attrs"]["id"])

    def test_no_script_element(self):
        self.assertFalse(
            any(e["tag"] == "script" for e in self.elements),
            "template must not contain a <script> element",
        )


if __name__ == "__main__":
    unittest.main()
