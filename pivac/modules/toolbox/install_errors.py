"""Turn raw `adb install` output into a stable code and a translation key."""
from __future__ import annotations

import re
from dataclasses import dataclass

_FAILURE = re.compile(r"\[([A-Z][A-Z0-9_]+)(?::[^\]]*)?\]")

# Android installer code -> translation key suffix (install.error.<suffix>)
KNOWN_CODES = {
    "INSTALL_FAILED_INSUFFICIENT_STORAGE": "insufficient_storage",
    "INSTALL_FAILED_VERSION_DOWNGRADE": "version_downgrade",
    "INSTALL_FAILED_UPDATE_INCOMPATIBLE": "update_incompatible",
    "INSTALL_FAILED_ALREADY_EXISTS": "already_exists",
    "INSTALL_FAILED_NO_MATCHING_ABIS": "no_matching_abis",
    "INSTALL_FAILED_OLDER_SDK": "older_sdk",
    "INSTALL_FAILED_INVALID_APK": "invalid_apk",
    "INSTALL_PARSE_FAILED_NOT_APK": "invalid_apk",
    "INSTALL_PARSE_FAILED_NO_CERTIFICATES": "no_certificates",
    "INSTALL_PARSE_FAILED_UNEXPECTED_EXCEPTION": "invalid_apk",
    "INSTALL_FAILED_USER_RESTRICTED": "user_restricted",
    "INSTALL_FAILED_MISSING_SHARED_LIBRARY": "missing_library",
    "INSTALL_FAILED_TEST_ONLY": "test_only",
}

# Transport-level problems (no installer code) matched by phrase.
_PHRASES = (
    ("unauthorized", "unauthorized"),
    ("device offline", "offline"),
    ("no devices/emulators found", "no_device"),
    ("more than one device", "multiple_devices"),
    ("device not found", "no_device"),
    ("no space left", "insufficient_storage"),
)


@dataclass(frozen=True)
class InstallOutcome:
    success: bool
    code: str | None
    message_key: str  # "install.success" or "install.error.<suffix>"


def classify_install_output(output: str) -> InstallOutcome:
    """Classify combined stdout/stderr of `adb install`."""
    text = output or ""
    if re.search(r"^\s*Success\s*$", text, re.MULTILINE):
        return InstallOutcome(True, None, "install.success")
    match = _FAILURE.search(text)
    if match:
        code = match.group(1)
        return InstallOutcome(False, code, f"install.error.{KNOWN_CODES.get(code, 'unknown')}")
    lowered = text.casefold()
    for phrase, suffix in _PHRASES:
        if phrase in lowered:
            return InstallOutcome(False, None, f"install.error.{suffix}")
    return InstallOutcome(False, None, "install.error.unknown")
