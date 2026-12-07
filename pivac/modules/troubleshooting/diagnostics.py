"""Pure helpers used by the ADB diagnostics and connection pages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pivac.modules.connection_manager.device_detection import (
    AdbDevice,
    DeviceScanResult,
    DeviceScanStatus,
    classify_adb_devices,
    parse_adb_devices,
)


@dataclass(frozen=True)
class QuestHealth:
    battery_percent: int | None = None
    storage_available_bytes: int | None = None
    android_version: str = ""


@dataclass(frozen=True)
class AdbDiagnostic:
    version: str
    devices: tuple[AdbDevice, ...]
    scan: DeviceScanResult
    health: QuestHealth | None = None


HEALTH_CHECK_COMMANDS = {
    "battery": ("shell", "dumpsys", "battery"),
    "storage": ("shell", "df", "-k", "/data"),
    "android": ("shell", "getprop", "ro.build.version.release"),
}


def build_health_check_arguments(serial: str, check: str) -> list[str]:
    """Build a targeted, read-only ADB health query without shell interpolation."""
    if not serial or any(character.isspace() for character in serial):
        raise ValueError("Invalid ADB serial")
    try:
        command = HEALTH_CHECK_COMMANDS[check]
    except KeyError as error:
        raise ValueError(f"Unsupported health check: {check}") from error
    return ["-s", serial, *command]


def make_diagnostic(version_output: str, devices_output: str) -> AdbDiagnostic:
    """Summarize already collected, read-only ADB output."""
    version = next(
        (line.strip() for line in version_output.splitlines() if "version" in line.casefold()),
        "",
    )
    devices = parse_adb_devices(devices_output)
    return AdbDiagnostic(version, devices, classify_adb_devices(devices_output))


def parse_battery_level(output: str) -> int | None:
    """Read the reported battery percentage from `dumpsys battery` output."""
    for line in output.splitlines():
        key, separator, value = line.partition(":")
        if separator and key.strip().casefold() == "level":
            try:
                level = int(value.strip())
            except ValueError:
                return None
            return level if 0 <= level <= 100 else None
    return None


def parse_data_available_bytes(output: str) -> int | None:
    """Read the available 1K-block count for the `/data` mount from `df -k`."""
    for line in output.splitlines():
        fields = line.split()
        if len(fields) < 6 or fields[-1] != "/data":
            continue
        try:
            # Android's df -k output columns are filesystem, size, used,
            # available, use%, and mount point.
            available_kb = int(fields[3])
        except ValueError:
            return None
        return available_kb * 1024 if available_kb >= 0 else None
    return None


def parse_android_version(output: str) -> str:
    return next((line.strip() for line in output.splitlines() if line.strip()), "")


def format_diagnostic_report(
    diagnostic: AdbDiagnostic,
    translate: Callable[..., str],
) -> str:
    """Create a shareable report without ADB serials or executable paths."""
    status_keys = {
        DeviceScanStatus.SUPPORTED: "connection.quest_found",
        DeviceScanStatus.NO_DEVICE: "connection.no_device",
        DeviceScanStatus.UNAUTHORIZED: "connection.unauthorized",
        DeviceScanStatus.OFFLINE: "connection.offline",
        DeviceScanStatus.UNSUPPORTED: "connection.unsupported",
    }
    if diagnostic.scan.status == DeviceScanStatus.SUPPORTED and diagnostic.scan.model_id:
        model = translate(f"device.{diagnostic.scan.model_id}")
        status = translate("connection.quest_found", model=model)
    else:
        status = translate(status_keys[diagnostic.scan.status])
    lines = [
        translate("diagnostics.report_title"),
        translate(
            "diagnostics.report_adb",
            version=diagnostic.version or translate("connection.adb_version_unknown"),
        ),
        translate("diagnostics.report_device_count", count=len(diagnostic.devices)),
        translate("diagnostics.report_status", status=status),
    ]
    if diagnostic.scan.model_id:
        model = translate(f"device.{diagnostic.scan.model_id}")
        lines.append(translate("diagnostics.report_model", model=model))
    health = diagnostic.health
    if health is not None:
        battery = (
            translate("diagnostics.value_percent", value=health.battery_percent)
            if health.battery_percent is not None
            else translate("diagnostics.value_unavailable")
        )
        storage = (
            translate(
                "diagnostics.value_gigabytes",
                value=f"{health.storage_available_bytes / (1024 ** 3):.1f}",
            )
            if health.storage_available_bytes is not None
            else translate("diagnostics.value_unavailable")
        )
        android = health.android_version or translate("diagnostics.value_unavailable")
        lines.extend(
            (
                translate("diagnostics.report_battery", value=battery),
                translate("diagnostics.report_storage", value=storage),
                translate("diagnostics.report_android", version=android),
            )
        )
    lines.append(translate("diagnostics.report_privacy"))
    return "\n".join(lines)
