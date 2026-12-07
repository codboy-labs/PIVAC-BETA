"""Extended read-only headset facts: battery, memory, storage, firmware."""
from __future__ import annotations

from dataclasses import dataclass

from .common import validate_serial

INFO_COMMANDS: dict[str, tuple[str, ...]] = {
    "battery": ("dumpsys", "battery"),
    "meminfo": ("cat", "/proc/meminfo"),
    "storage": ("df", "-k", "/data"),
    "firmware": ("getprop", "ro.build.display.id"),
    "sdk": ("getprop", "ro.build.version.sdk"),
}


def build_info_arguments(serial: str, check: str) -> list[str]:
    if check not in INFO_COMMANDS:
        raise KeyError(f"Unsupported info check: {check}")
    return ["-s", validate_serial(serial), "shell", *INFO_COMMANDS[check]]


@dataclass(frozen=True)
class BatteryDetails:
    level: int | None
    temperature_c: float | None
    charging: bool | None


def parse_battery_details(output: str) -> BatteryDetails:
    """Parse `dumpsys battery` (temperature is reported in tenths of °C)."""
    values: dict[str, str] = {}
    for line in (output or "").splitlines():
        key, sep, value = line.partition(":")
        if sep:
            values[key.strip().casefold()] = value.strip()

    def to_int(key: str) -> int | None:
        try:
            return int(values[key])
        except (KeyError, ValueError):
            return None

    level, temp, status = to_int("level"), to_int("temperature"), to_int("status")
    return BatteryDetails(
        level=level,
        temperature_c=None if temp is None else temp / 10.0,
        charging=None if status is None else status in (2, 5),  # 2 charging, 5 full
    )


@dataclass(frozen=True)
class MemoryDetails:
    total_bytes: int | None
    available_bytes: int | None


def parse_meminfo(output: str) -> MemoryDetails:
    fields: dict[str, int] = {}
    for line in (output or "").splitlines():
        key, sep, rest = line.partition(":")
        parts = rest.split()
        if sep and parts:
            try:
                fields[key.strip()] = int(parts[0]) * 1024  # /proc/meminfo is in kB
            except ValueError:
                continue
    return MemoryDetails(fields.get("MemTotal"), fields.get("MemAvailable"))


@dataclass(frozen=True)
class StorageDetails:
    total_bytes: int
    used_bytes: int
    available_bytes: int

    @property
    def used_percent(self) -> int:
        return round(100 * self.used_bytes / self.total_bytes) if self.total_bytes else 0


def parse_storage(output: str) -> StorageDetails | None:
    """Parse the `/data` line of `df -k` (1K blocks)."""
    for line in (output or "").splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[-1] == "/data":
            try:
                total, used, avail = (int(p) * 1024 for p in parts[1:4])
            except ValueError:
                return None
            return StorageDetails(total, used, avail)
    return None


def parse_property(output: str) -> str | None:
    value = next((l.strip() for l in (output or "").splitlines() if l.strip()), "")
    return value or None


GIB = 1024 ** 3


def health_hints(battery: BatteryDetails | None, storage: StorageDetails | None) -> tuple[str, ...]:
    """Translation-key suffixes (`hint.<name>`) for things worth fixing."""
    hints: list[str] = []
    if battery:
        if battery.level is not None and battery.level < 20 and not battery.charging:
            hints.append("low_battery")
        if battery.temperature_c is not None and battery.temperature_c >= 40:
            hints.append("hot_battery")
    if storage and storage.available_bytes < 5 * GIB:
        hints.append("low_storage")
    return tuple(hints)
