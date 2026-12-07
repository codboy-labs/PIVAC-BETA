"""List and remove user-installed apps (uninstall needs explicit confirmation)."""
from __future__ import annotations

from .common import validate_package, validate_serial

# Quest system and store components; PIVAC never offers to remove these.
PROTECTED_PREFIXES = ("com.oculus.", "com.meta.", "com.facebook.", "com.android.", "android.")
PROTECTED_EXACT = ("android", "com.oculus", "com.meta", "com.facebook", "com.android")


def build_list_packages_arguments(serial: str) -> list[str]:
    """Read-only: third-party packages only (`pm list packages -3`)."""
    return ["-s", validate_serial(serial), "shell", "pm", "list", "packages", "-3"]


def parse_package_list(output: str) -> tuple[str, ...]:
    """Parse `package:<name>` lines into a sorted tuple of valid names."""
    found: set[str] = set()
    for line in (output or "").splitlines():
        line = line.strip()
        if not line.startswith("package:"):
            continue
        name = line[len("package:"):].strip()
        try:
            found.add(validate_package(name))
        except ValueError:
            continue
    return tuple(sorted(found, key=str.casefold))


def is_protected_package(package: str) -> bool:
    return package in PROTECTED_EXACT or package.startswith(PROTECTED_PREFIXES)


def build_uninstall_arguments(serial: str, package: str) -> list[str]:
    """Changes the headset: call only after the user confirmed this package."""
    validate_package(package)
    if is_protected_package(package):
        raise ValueError("Protected system package")
    return ["-s", validate_serial(serial), "uninstall", package]


def uninstall_succeeded(output: str) -> bool:
    return any(line.strip() == "Success" for line in (output or "").splitlines())
