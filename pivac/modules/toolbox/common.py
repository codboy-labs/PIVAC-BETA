"""Shared argument validation. Helpers build QProcess argument lists only."""
from __future__ import annotations

import re

PACKAGE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


def validate_serial(serial: str) -> str:
    """Reject empty serials, whitespace and anything that looks like an option."""
    if not serial or serial.startswith("-") or any(c.isspace() for c in serial):
        raise ValueError("Invalid ADB serial")
    return serial


def validate_package(package: str) -> str:
    """Accept only well-formed Android package names (e.g. com.studio.game)."""
    if not isinstance(package, str) or len(package) > 255 or not PACKAGE_NAME.fullmatch(package):
        raise ValueError("Invalid Android package name")
    return package
