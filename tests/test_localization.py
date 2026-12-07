import tempfile
import unittest
from pathlib import Path

from pivac.localization.catalog import TranslationCatalog


class TranslationCatalogTests(unittest.TestCase):
    def test_russian_and_english_have_identical_keys(self):
        catalog = TranslationCatalog()
        self.assertGreater(len(catalog.keys()), 40)

    def test_catalog_formats_values(self):
        catalog = TranslationCatalog()
        self.assertEqual(catalog.text("en", "app.version", version="1.0.0-beta.1"), "Version 1.0.0-beta.1")
        self.assertEqual(catalog.text("ru", "app.version", version="1.0.0-beta.1"), "Версия 1.0.0-beta.1")

    def test_removed_setup_wizard_has_no_user_facing_translations(self):
        catalog = TranslationCatalog()
        self.assertNotIn("nav.setup", catalog.keys())
        self.assertFalse(any(key.startswith(("wizard.", "setup.step.", "feature.setup.")) for key in catalog.keys()))

    def test_missing_translation_key_fails_clearly(self):
        catalog = TranslationCatalog()
        with self.assertRaisesRegex(KeyError, "missing.key"):
            catalog.text("en", "missing.key")

    def test_mismatched_catalogs_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            translations = Path(directory)
            (translations / "ru.json").write_text('{"only.ru":"текст"}', encoding="utf-8")
            (translations / "en.json").write_text('{"only.en":"text"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "mismatched keys"):
                TranslationCatalog(translations)


if __name__ == "__main__":
    unittest.main()
