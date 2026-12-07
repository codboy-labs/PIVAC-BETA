import json
import tempfile
import unittest
from pathlib import Path

from pivac.core.settings import SettingsStore


class SettingsStoreTests(unittest.TestCase):
    def test_default_language_is_russian_when_no_file_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = SettingsStore(Path(directory) / "settings.json")
            self.assertEqual(settings.load(), {"language": "ru"})

    def test_language_preference_is_saved_and_reloaded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "settings.json"
            SettingsStore(path).save_language("en")
            self.assertEqual(SettingsStore(path).load()["language"], "en")
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"language": "en"})

    def test_invalid_saved_language_resets_to_russian(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text('{"language":"fr"}', encoding="utf-8")
            self.assertEqual(SettingsStore(path).load()["language"], "ru")

    def test_unsupported_language_cannot_be_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = SettingsStore(Path(directory) / "settings.json")
            with self.assertRaises(ValueError):
                settings.save_language("fr")

    def test_adb_path_persists_without_overwriting_language(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            settings = SettingsStore(path)
            settings.save_language("en")
            settings.save_adb_path("C:/Android/platform-tools/adb.exe")
            saved = SettingsStore(path).load()
            self.assertEqual(saved["language"], "en")
            self.assertEqual(saved["adb_path"], "C:/Android/platform-tools/adb.exe")

    def test_custom_community_links_persist_locally(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = SettingsStore(Path(directory) / "settings.json")
            settings.save_language("en")
            links = [{"title": "Quest guide", "url": "https://example.org/quest"}]
            settings.save_community_links(links)
            self.assertEqual(settings.load_community_links(), links)
            self.assertEqual(settings.load()["language"], "en")


if __name__ == "__main__":
    unittest.main()
