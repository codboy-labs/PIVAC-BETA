"""Application preferences and user-configurable links."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


SUPPORTED_LANGUAGES = ("ru", "en")


def default_settings_path() -> Path:
    """Return the platform's per-user PIVAC settings path."""
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "PIVAC" / "settings.json"


class SettingsStore:
    """Read and atomically write non-sensitive application preferences."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else default_settings_path()

    def load(self) -> dict[str, Any]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"language": "ru"}
        if not isinstance(data, dict):
            return {"language": "ru"}
        language = data.get("language")
        if language not in SUPPORTED_LANGUAGES:
            data["language"] = "ru"
        return data

    def save_language(self, language: str) -> None:
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language: {language}")
        data = self.load()
        data["language"] = language
        self._write(data)

    def save_adb_path(self, adb_path: str) -> None:
        data = self.load()
        data["adb_path"] = adb_path
        self._write(data)

    def load_community_links(self) -> list[dict[str, str]]:
        links = self.load().get("community_links", [])
        if not isinstance(links, list):
            return []
        return [
            {"title": item["title"], "url": item["url"]}
            for item in links
            if isinstance(item, dict)
            and isinstance(item.get("title"), str)
            and isinstance(item.get("url"), str)
        ]

    def save_community_links(self, links: list[dict[str, str]]) -> None:
        data = self.load()
        data["community_links"] = links
        self._write(data)

    def _write(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.path.parent, delete=False
            ) as temp_file:
                temp_file.write(payload)
                temp_file.flush()
                os.fsync(temp_file.fileno())
                temp_path = Path(temp_file.name)
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()
