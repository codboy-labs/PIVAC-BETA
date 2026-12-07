"""Validation helpers for user-configurable community links."""

from __future__ import annotations

from urllib.parse import urlsplit


def validate_web_link(title: str, url: str) -> tuple[str, str]:
    clean_title = " ".join(title.split()).strip()
    clean_url = url.strip()
    if not clean_title or len(clean_title) > 80:
        raise ValueError("title")
    if len(clean_url) > 500:
        raise ValueError("url")
    parsed = urlsplit(clean_url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("url")
    if parsed.username or parsed.password:
        raise ValueError("url")
    return clean_title, clean_url
