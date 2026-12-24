"""Render checks for the catalog refresh diff template.

Renders app/templates/catalog_refresh_diff.html with Jinja2 only. Imports no
app code, starts no server, model or queue.
"""
import pathlib
import unittest

try:
    import jinja2
except ImportError:  # pragma: no cover
    jinja2 = None

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATES = REPO_ROOT / "app" / "templates"
TEMPLATE_NAME = "catalog_refresh_diff.html"

ROW = {
    "catalog_item_id": 7,
    "name": "Oak leg",
    "old_price": 10.0,
    "new_price": 12.5,
    "pct_change": 25.0,
    "status": "changed",
    "room_line_count": 2,
}


@unittest.skipIf(jinja2 is None, "jinja2 not installed")
class CatalogRefreshDiffTemplateTest(unittest.TestCase):
    def setUp(self):
        env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(TEMPLATES)),
            autoescape=True,
        )
        self.template = env.get_template(TEMPLATE_NAME)
        self.source = (TEMPLATES / TEMPLATE_NAME).read_text(encoding="utf-8")

    def render(self, **ctx):
        base = {"rows": [], "pending_count": 0, "last_verified": "2026-12-20", "error": None}
        base.update(ctx)
        return self.template.render(**base)

    def test_empty_rows_shows_no_pending(self):
        out = self.render(rows=[], error=None)
        self.assertIn("No pending changes.", out)

    def test_error_shows_message_and_disabled_apply(self):
        out = self.render(rows=[], error="read failed")
        self.assertIn("read failed", out)
        self.assertNotIn("No pending changes.", out)
        self.assertIn('id="apply-btn"', out)
        apply_tag = out[out.index('id="apply-btn"') - 60: out.index('id="apply-btn"') + 80]
        self.assertIn("disabled", apply_tag)

    def test_form_action_and_checkbox_names(self):
        out = self.render(rows=[ROW], pending_count=1)
        self.assertIn('action="/catalog/refresh-diff/apply"', out)
        self.assertIn('name="item_id"', out)
        self.assertIn('value="7"', out)
        self.assertIn('id="apply-btn"', out)

    def test_none_prices_render_dash(self):
        row = dict(ROW, old_price=None, pct_change=None)
        out = self.render(rows=[row], pending_count=1)
        self.assertIn("—", out)
        self.assertNotIn("None", out)

    def test_header_line_shows_count_and_date(self):
        out = self.render(rows=[ROW], pending_count=3)
        self.assertIn("3 pending", out)
        self.assertIn("last verified 2026-12-20", out)

    def test_narrow_media_rule_present(self):
        self.assertIn("@media (max-width: 23.4375rem)", self.source)
        self.assertIn("attr(data-label)", self.source)


if __name__ == "__main__":
    unittest.main()
