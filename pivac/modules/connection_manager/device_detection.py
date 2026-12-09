"""Pure parsing and lookup helpers for read-only ADB device discovery."""

from __future__ import annotations

import os
import re
import shutil
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class DeviceScanStatus(str, Enum):
    SUPPORTED = "supported"
    NO_DEVICE = "no_device"
    UNAUTHORIZED = "unauthorized"
    OFFLINE = "offline"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True)
class AdbDevice:
    serial: str
    state: str
    model: str
    product: str


@dataclass(frozen=True)
class DeviceScanResult:
    status: DeviceScanStatus
    model_id: str | None = None
    raw_model: str = ""


SUPPORTED_MODELS = {
    "quest2": ("quest 2", "meta quest 2", "oculus quest 2"),
    "quest3": ("quest 3", "meta quest 3", "oculus quest 3"),
    "quest3s": ("quest 3s", "meta quest 3s", "oculus quest 3s"),
}


def identify_quest_model(model: str) -> str | None:
    """Map common ADB model strings to supported model IDs."""
    normalized = re.sub(r"[_-]+", " ", model).casefold()
    normalized = re.sub(r"\s+", " ", normalized).strip()
    compact = normalized.replace(" ", "")
    # Test 3S first so a model string containing "Quest 3S" is never read as Quest 3.
    for model_id in ("quest3s", "quest3", "quest2"):
        aliases = SUPPORTED_MODELS[model_id]
        if any(
            compact == re.sub(r"\s+", "", alias)
            or re.search(rf"(?<!\w){re.escape(alias)}(?:\s|$)", normalized)
            for alias in aliases
        ):
            return model_id
    return None


def parse_adb_devices(output: str) -> tuple[AdbDevice, ...]:
    """Parse the textual output from `adb devices -l` without invoking ADB."""
    devices: list[AdbDevice] = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.casefold().startswith("list of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        attributes: dict[str, str] = {}
        for part in parts[2:]:
            key, separator, value = part.partition(":")
            if separator:
                attributes[key.casefold()] = value
        devices.append(
            AdbDevice(
                serial=parts[0],
                state=parts[1].casefold(),
                model=attributes.get("model", ""),
                product=attributes.get("product", ""),
            )
        )
    return tuple(devices)


def classify_adb_devices(output: str) -> DeviceScanResult:
    """Return a supported model only for an authorized, online ADB device."""
    devices = parse_adb_devices(output)
    for device in devices:
        if device.state == "device":
            model_id = identify_quest_model(device.model)
            if model_id:
                return DeviceScanResult(DeviceScanStatus.SUPPORTED, model_id, device.model)
    if any(device.state == "unauthorized" for device in devices):
        return DeviceScanResult(DeviceScanStatus.UNAUTHORIZED)
    if any(device.state == "offline" for device in devices):
        return DeviceScanResult(DeviceScanStatus.OFFLINE)
    if any(device.state == "device" for device in devices):
        return DeviceScanResult(DeviceScanStatus.UNSUPPORTED)
    return DeviceScanResult(DeviceScanStatus.NO_DEVICE)


def _adb_executable_names() -> tuple[str, ...]:
    return ("adb.exe",) if os.name == "nt" else ("adb", "adb.exe")


def is_valid_adb_executable(path: Path) -> bool:
    """Return True when `path` is an existing ADB binary for the current OS."""
    try:
        return path.name.casefold() in _adb_executable_names() and path.is_file()
    except OSError:
        return False


def find_adb(
    configured_path: str | None = None,
    environ: dict[str, str] | None = None,
) -> Path | None:
    """Find an existing adb executable without downloading or installing it."""
    env = os.environ if environ is None else environ
    exe_names = _adb_executable_names()
    candidates: list[Path] = []
    if configured_path:
        candidates.append(Path(configured_path))

    for exe_name in exe_names:
        path_match = shutil.which(exe_name, path=env.get("PATH"))
        if path_match:
            candidates.append(Path(path_match))

    for variable in ("ANDROID_SDK_ROOT", "ANDROID_HOME"):
        sdk_root = env.get(variable)
        if sdk_root:
            for exe_name in exe_names:
                candidates.append(Path(sdk_root) / "platform-tools" / exe_name)

    local_app_data = env.get("LOCALAPPDATA")
    if local_app_data:
        for exe_name in exe_names:
            candidates.append(Path(local_app_data) / "Android" / "Sdk" / "platform-tools" / exe_name)

    home = Path.home()
    for exe_name in exe_names:
        candidates.append(home / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools" / exe_name)
        candidates.append(home / "Android" / "Sdk" / "platform-tools" / exe_name)

    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        for exe_name in exe_names:
            candidates.append(Path(bundle_root) / "platform-tools" / exe_name)
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        for exe_name in exe_names:
            candidates.append(exe_dir / "platform-tools" / exe_name)

    # Keep a portable, project-local Android Platform Tools copy as a fallback.
    project_root = Path(__file__).resolve().parents[3]
    for exe_name in exe_names:
        candidates.append(project_root / "platform-tools" / exe_name)

    for candidate in candidates:
        if is_valid_adb_executable(candidate):
            try:
                return candidate.resolve()
            except OSError:
                continue
    return None
