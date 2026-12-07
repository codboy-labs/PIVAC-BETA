"""Wireless ADB over the local network (home Wi-Fi only; never public IPs)."""
from __future__ import annotations

import ipaddress
import re

from .common import validate_serial

DEFAULT_PORT = 5555
_INET = re.compile(r"\binet\s+(\d{1,3}(?:\.\d{1,3}){3})/\d+")
_HOME_NETWORKS = tuple(
    ipaddress.IPv4Network(network)
    for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def _is_home_lan(address: ipaddress.IPv4Address) -> bool:
    return (
        any(address in network for network in _HOME_NETWORKS)
        and not address.is_loopback
        and not address.is_link_local
        and not address.is_multicast
        and not address.is_unspecified
        and not address.is_reserved
    )


def build_get_ip_arguments(serial: str) -> list[str]:
    """Read-only: ask the headset for its Wi-Fi address."""
    return ["-s", validate_serial(serial), "shell", "ip", "-f", "inet", "addr", "show", "wlan0"]


def parse_wifi_ip(output: str) -> str | None:
    match = _INET.search(output or "")
    if not match:
        return None
    try:
        address = ipaddress.IPv4Address(match.group(1))
    except ValueError:
        return None
    return str(address) if _is_home_lan(address) else None


def validate_endpoint(host: str, port: int = DEFAULT_PORT) -> str:
    """Return `host:port`. Only private LAN IPv4 addresses are accepted."""
    try:
        address = ipaddress.IPv4Address(host.strip())
    except ValueError as exc:
        raise ValueError("Invalid IPv4 address") from exc
    if not _is_home_lan(address):
        raise ValueError("Only local network addresses are allowed")
    if not isinstance(port, int) or not 1024 <= port <= 65535:
        raise ValueError("Invalid port")
    return f"{address}:{port}"


def build_tcpip_arguments(serial: str, port: int = DEFAULT_PORT) -> list[str]:
    """Switches adbd to TCP mode until reboot: needs user confirmation."""
    if not 1024 <= port <= 65535:
        raise ValueError("Invalid port")
    return ["-s", validate_serial(serial), "tcpip", str(port)]


def build_connect_arguments(host: str, port: int = DEFAULT_PORT) -> list[str]:
    return ["connect", validate_endpoint(host, port)]


def build_disconnect_arguments(host: str, port: int = DEFAULT_PORT) -> list[str]:
    return ["disconnect", validate_endpoint(host, port)]


def parse_connect_result(output: str) -> str:
    """Return connected | already_connected | refused | timeout | failed."""
    text = (output or "").casefold()
    if "already connected" in text:
        return "already_connected"
    if "connected to" in text and "cannot" not in text and "failed" not in text:
        return "connected"
    if "refused" in text:
        return "refused"
    if "timed out" in text or "timeout" in text:
        return "timeout"
    return "failed"
