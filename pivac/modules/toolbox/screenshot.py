"""Headset screenshots through `adb exec-out` (binary-safe PNG on stdout)."""
from __future__ import annotations

from .common import validate_serial

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def build_screenshot_arguments(serial: str) -> list[str]:
    return ["-s", validate_serial(serial), "exec-out", "screencap", "-p"]


def looks_like_png(data: bytes) -> bool:
    return bytes(data[:8]) == PNG_SIGNATURE
