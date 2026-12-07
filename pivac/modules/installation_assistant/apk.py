"""Conservative APK container inspection and argument construction."""

from __future__ import annotations

import hmac
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


MAX_APK_SIZE = 4 * 1024 * 1024 * 1024
MAX_APK_ENTRIES = 50_000
ABI_NAME = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


@dataclass(frozen=True)
class ApkInspection:
    valid: bool
    size_bytes: int = 0
    reason: str = ""
    entry_count: int = 0
    dex_count: int = 0
    native_abis: tuple[str, ...] = ()


@dataclass(frozen=True)
class ApkCompatibility:
    status: str
    matching_abis: tuple[str, ...] = ()


def compare_sha256(expected: str, actual: str) -> str:
    """Compare a publisher-provided SHA-256 digest with a locally computed one."""
    normalized_expected = expected.strip()
    normalized_actual = actual.strip()
    if not SHA256_PATTERN.fullmatch(normalized_expected):
        return "invalid"
    if not SHA256_PATTERN.fullmatch(normalized_actual):
        return "not_ready"
    return "match" if hmac.compare_digest(
        normalized_expected.casefold(), normalized_actual.casefold()
    ) else "mismatch"


def inspect_apk(path: Path | str) -> ApkInspection:
    """Check that a selected file is a bounded ZIP APK with a manifest entry.

    The result includes simple archive facts only. It does not parse the binary
    Android manifest or verify publisher identity, cryptographic signatures,
    Android compatibility, or APK safety. No data is extracted or downloaded.
    """
    candidate = Path(path)
    try:
        if candidate.suffix.casefold() != ".apk":
            return ApkInspection(False, reason="extension")
        if not candidate.is_file():
            return ApkInspection(False, reason="missing")
        size = candidate.stat().st_size
        if size <= 0:
            return ApkInspection(False, reason="empty")
        if size > MAX_APK_SIZE:
            return ApkInspection(False, size, "too_large")
        with zipfile.ZipFile(candidate) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_APK_ENTRIES:
                return ApkInspection(False, size, "too_many_entries")
            manifest = next(
                (item for item in entries if item.filename == "AndroidManifest.xml"),
                None,
            )
            if manifest is None or manifest.file_size <= 0:
                return ApkInspection(False, size, "manifest")
            dex_count = sum(
                1
                for item in entries
                if PurePosixPath(item.filename).suffix.casefold() == ".dex"
                and PurePosixPath(item.filename).name.casefold().startswith("classes")
            )
            abis_found: set[str] = set()
            for item in entries:
                parts = PurePosixPath(item.filename).parts
                if (
                    len(parts) >= 3
                    and parts[0].casefold() == "lib"
                    and ABI_NAME.fullmatch(parts[1])
                    and parts[-1].casefold().endswith(".so")
                ):
                    abis_found.add(parts[1])
        native_abis = tuple(sorted(abis_found))
        return ApkInspection(
            True,
            size,
            "ok",
            entry_count=len(entries),
            dex_count=dex_count,
            native_abis=native_abis,
        )
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile, RuntimeError):
        return ApkInspection(False, reason="invalid_archive")


def parse_device_abis(output: str) -> tuple[str, ...]:
    """Parse the comma-separated ABI list returned by Android getprop."""
    return tuple(
        sorted(
            {
                value.strip()
                for value in output.strip().split(",")
                if ABI_NAME.fullmatch(value.strip())
            }
        )
    )


def compare_apk_abis(
    apk_abis: tuple[str, ...], device_abis: tuple[str, ...]
) -> ApkCompatibility:
    """Compare bundled native-code ABIs; this is not a full compatibility check."""
    if not apk_abis:
        return ApkCompatibility("no_native_code")
    if not device_abis:
        return ApkCompatibility("unknown")
    matching = tuple(sorted(set(apk_abis).intersection(device_abis)))
    return ApkCompatibility("match" if matching else "mismatch", matching)


def build_device_abi_query_arguments(serial: str) -> list[str]:
    """Build a read-only query for the selected device's supported ABIs."""
    if not serial or any(character.isspace() for character in serial):
        raise ValueError("Invalid ADB serial")
    return ["-s", serial, "shell", "getprop", "ro.product.cpu.abilist"]


def build_install_arguments(serial: str, apk_path: Path | str) -> list[str]:
    """Build QProcess arguments; never interpolate paths into a shell string."""
    if not serial or any(character.isspace() for character in serial):
        raise ValueError("Invalid ADB serial")
    return ["-s", serial, "install", str(Path(apk_path))]
