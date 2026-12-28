from __future__ import annotations

from urllib.parse import urlsplit


def is_http_url(value: object) -> bool:
    """True only for absolute http or https URLs. Never raises."""
    if not isinstance(value, str):
        return False
    try:
        parts = urlsplit(value)
    except ValueError:
        return False
    return parts.scheme.lower() in ("http", "https") and bool(parts.netloc)


def resolve_source_link(website_link: str | None, manual_url: str | None) -> str | None:
    """Prefer the catalog link, then the manual URL, else None."""
    if is_http_url(website_link):
        return website_link
    if is_http_url(manual_url):
        return manual_url
    return None


def resolve_source_url(website_link: str | None, manual_url: str | None) -> str | None:
    """Alias of resolve_source_link: catalog link, then manual URL, else None."""
    return resolve_source_link(website_link, manual_url)
