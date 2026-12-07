"""Copy game data (OBB) next to a sideloaded APK."""
from __future__ import annotations

import re
from pathlib import Path

from .common import validate_package, validate_serial

OBB_DIR = "/sdcard/Android/obb"
_OBB_NAME = re.compile(r"^(main|patch)\.(\d{1,10})\.(?P<package>[A-Za-z0-9_.]+)\.obb$")


def parse_obb_filename(name: str) -> tuple[str, int, str]:
    """Return (kind, version, package) for names like main.12.com.studio.game.obb."""
    match = _OBB_NAME.fullmatch(name)
    if not match:
        raise ValueError("Not a standard OBB file name")
    package = validate_package(match.group("package"))
    return match.group(1), int(match.group(2)), package


def build_obb_mkdir_arguments(serial: str, package: str) -> list[str]:
    return ["-s", validate_serial(serial), "shell", "mkdir", "-p", f"{OBB_DIR}/{validate_package(package)}"]


def build_obb_push_arguments(serial: str, obb_path: str | Path) -> list[str]:
    """Changes the headset: copies one .obb into its package folder."""
    path = Path(obb_path)
    _, _, package = parse_obb_filename(path.name)
    return ["-s", validate_serial(serial), "push", str(path), f"{OBB_DIR}/{package}/{path.name}"]


def push_succeeded(output: str) -> bool:
    text = (output or "").casefold()
    return "file pushed" in text or "files pushed" in text
