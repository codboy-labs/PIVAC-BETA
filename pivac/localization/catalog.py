"""Strict translation catalog: each language must provide every UI key."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


SUPPORTED_LANGUAGES = ("ru", "en")


def _default_translations_dir() -> Path:
    bundle_root = getattr(sys, "_MEIPASS", None)
    if bundle_root:
        bundled = Path(bundle_root) / "pivac" / "localization" / "translations"
        if bundled.is_dir():
            return bundled
    return Path(__file__).with_name("translations")


TRANSLATIONS_DIR = _default_translations_dir()


class TranslationCatalog:
    def __init__(self, translations_dir: Path | str | None = None) -> None:
        self.translations_dir = Path(translations_dir or TRANSLATIONS_DIR)
        self._catalogs = {
            language: self._load(language) for language in SUPPORTED_LANGUAGES
        }
        key_sets = {language: set(values) for language, values in self._catalogs.items()}
        reference = key_sets[SUPPORTED_LANGUAGES[0]]
        mismatches = {
            language: sorted(reference.symmetric_difference(keys))
            for language, keys in key_sets.items()
            if keys != reference
        }
        if mismatches:
            raise ValueError(f"Translation catalogs have mismatched keys: {mismatches}")

    def _load(self, language: str) -> dict[str, str]:
        path = self.translations_dir / f"{language}.json"
        data: Any = json.loads(path.read_text(encoding="utf-8"))
        additions_paths = (
            self.translations_dir / f"{language}_modules.json",
            self.translations_dir / f"toolbox_{language}.json",
            self.translations_dir / f"toolbox_ui_{language}.json",
        )
        for additions_path in additions_paths:
            if not additions_path.is_file():
                continue
            additions: Any = json.loads(additions_path.read_text(encoding="utf-8"))
            if not isinstance(additions, dict):
                raise ValueError(f"Invalid translation additions: {additions_path}")
            data = {**data, **additions}
        if not isinstance(data, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in data.items()
        ):
            raise ValueError(f"Invalid translation catalog: {path}")
        return data

    def text(self, language: str, key: str, **values: object) -> str:
        if language not in self._catalogs:
            raise ValueError(f"Unsupported language: {language}")
        try:
            message = self._catalogs[language][key]
        except KeyError as error:
            raise KeyError(f"Missing translation key: {key}") from error
        return message.format(**values)

    def keys(self) -> frozenset[str]:
        return frozenset(self._catalogs[SUPPORTED_LANGUAGES[0]])
