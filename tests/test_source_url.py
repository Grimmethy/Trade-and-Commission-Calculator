import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from app.source_url import validate_source_url  # noqa: E402


class ValidateSourceUrlTests(unittest.TestCase):
    """Test suite for validate_source_url."""

    def test_empty_string_returns_none(self):
        """Empty string returns None."""
        self.assertIsNone(validate_source_url(""))

    def test_whitespace_only_returns_none(self):
        """Whitespace-only string returns None."""
        self.assertIsNone(validate_source_url("   "))
        self.assertIsNone(validate_source_url("\t\n"))

    def test_valid_http_url(self):
        """Valid HTTP URL is returned normalized."""
        self.assertEqual(validate_source_url("http://example.com"), "http://example.com")

    def test_valid_https_url(self):
        """Valid HTTPS URL is returned normalized."""
        self.assertEqual(validate_source_url("https://example.com"), "https://example.com")

    def test_url_with_path(self):
        """URL with path is returned normalized."""
        url = "https://example.com/path/to/page"
        self.assertEqual(validate_source_url(url), url)

    def test_url_with_query(self):
        """URL with query string is returned normalized."""
        url = "https://example.com?query=1"
        self.assertEqual(validate_source_url(url), url)

    def test_url_with_fragment(self):
        """URL with fragment is returned normalized."""
        url = "https://example.com#section"
        self.assertEqual(validate_source_url(url), url)

    def test_url_with_credentials(self):
        """URL with credentials is returned normalized."""
        url = "https://user:pass@example.com"
        self.assertEqual(validate_source_url(url), url)

    def test_strips_leading_trailing_whitespace(self):
        """Leading and trailing whitespace is stripped."""
        url = "  https://example.com  "
        self.assertEqual(validate_source_url(url), "https://example.com")

    def test_javascript_scheme_raises_value_error(self):
        """javascript: scheme raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url("javascript:alert(1)")
        self.assertIn("Invalid scheme", str(ctx.exception))

    def test_data_scheme_raises_value_error(self):
        """data: scheme raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url("data:text/html,<h1>Hello</h1>")
        self.assertIn("Invalid scheme", str(ctx.exception))

    def test_no_scheme_raises_value_error(self):
        """URL without scheme raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url("example.com")
        self.assertIn("Invalid scheme", str(ctx.exception))

    def test_ftp_scheme_raises_value_error(self):
        """FTP scheme raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url("ftp://example.com")
        self.assertIn("Invalid scheme", str(ctx.exception))

    def test_empty_host_raises_value_error(self):
        """URL with empty host raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url("https://")
        self.assertIn("non-empty host", str(ctx.exception))

    def test_non_string_raises_value_error(self):
        """Non-string input raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url(123)
        self.assertIn("Expected string", str(ctx.exception))

    def test_none_raises_value_error(self):
        """None input raises ValueError."""
        with self.assertRaises(ValueError) as ctx:
            validate_source_url(None)
        self.assertIn("Expected string", str(ctx.exception))

    def test_case_insensitive_scheme(self):
        """Scheme is case-insensitive."""
        self.assertEqual(validate_source_url("HTTP://EXAMPLE.COM"), "HTTP://EXAMPLE.COM")
        self.assertEqual(validate_source_url("HTTPS://EXAMPLE.COM"), "HTTPS://EXAMPLE.COM")


if __name__ == "__main__":
    unittest.main()
