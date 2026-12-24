"""Pure source URL validator.

No I/O. Returns a normalized URL string or None for empty input.
Raises ValueError for invalid schemes.
"""

from __future__ import annotations

from urllib.parse import urlsplit


def validate_source_url(raw: object) -> str | None:
    """Validate and normalize a source URL.

    Args:
        raw: The URL string to validate.

    Returns:
        The stripped URL if valid, None if empty/whitespace-only.

    Raises:
        ValueError: If the URL has an invalid scheme (not http/https)
            or if the URL has no host.
    """
    if not isinstance(raw, str):
        raise ValueError(f"Expected string, got {type(raw).__name__}")

    stripped = raw.strip()
    if not stripped:
        return None

    try:
        parts = urlsplit(stripped)
    except ValueError:
        raise ValueError(f"Invalid URL: {raw!r}")

    if parts.scheme.lower() not in ("http", "https"):
        raise ValueError(
            f"Invalid scheme: {parts.scheme!r}. Must be http or https."
        )

    if not parts.netloc:
        raise ValueError(f"URL must have a non-empty host: {stripped!r}")

    return stripped
