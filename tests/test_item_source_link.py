import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from app.item_source_link import is_http_url, resolve_source_link, resolve_source_url  # noqa: E402


class IsHttpUrlTests(unittest.TestCase):
    def test_accepts_http_and_https(self):
        self.assertTrue(is_http_url("https://example.com"))
        self.assertTrue(is_http_url("http://example.com/x"))

    def test_accepts_uppercase_scheme(self):
        self.assertTrue(is_http_url("HTTPS://Example.com"))

    def test_rejects_other_schemes_and_bare_hosts(self):
        self.assertFalse(is_http_url("javascript:alert(1)"))
        self.assertFalse(is_http_url("ftp://x"))
        self.assertFalse(is_http_url("example.com"))
        self.assertFalse(is_http_url(""))

    def test_rejects_non_strings(self):
        self.assertFalse(is_http_url(None))
        self.assertFalse(is_http_url(42))

    def test_rejects_scheme_without_host(self):
        self.assertFalse(is_http_url("https://"))
        self.assertFalse(is_http_url("http:///path"))

    def test_rejects_unparseable_url(self):
        self.assertFalse(is_http_url("http://[::1"))


class ResolveSourceLinkTests(unittest.TestCase):
    def test_catalog_link_wins_when_valid(self):
        self.assertEqual(resolve_source_link("https://a.example", "https://b.example"), "https://a.example")

    def test_falls_back_to_manual_when_catalog_invalid(self):
        self.assertEqual(resolve_source_link("javascript:x", "https://b.example"), "https://b.example")
        self.assertEqual(resolve_source_link(None, "https://b.example"), "https://b.example")

    def test_none_when_nothing_valid(self):
        self.assertIsNone(resolve_source_link(None, None))
        self.assertIsNone(resolve_source_link("javascript:x", "ftp://y"))

    def test_empty_catalog_falls_back_to_manual(self):
        self.assertEqual(resolve_source_link("", "https://b.example"), "https://b.example")

    def test_valid_catalog_kept_when_manual_invalid(self):
        self.assertEqual(resolve_source_link("https://a.example", "javascript:x"), "https://a.example")

    def test_non_string_manual_ignored(self):
        self.assertIsNone(resolve_source_link(None, 42))


class ResolveSourceUrlTests(unittest.TestCase):
    def test_delegates_to_resolve_source_link(self):
        self.assertEqual(resolve_source_url("https://a.example", "https://b.example"), "https://a.example")
        self.assertEqual(resolve_source_url("javascript:x", "https://b.example"), "https://b.example")
        self.assertIsNone(resolve_source_url(None, None))


if __name__ == "__main__":
    unittest.main()
