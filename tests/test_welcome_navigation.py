import os
import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.installation_assistant.apk import inspect_apk
from pivac.modules.troubleshooting.diagnostics import make_diagnostic
from pivac.ui.main_window import MainWindow


class WelcomeNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.catalog = TranslationCatalog()

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.window = MainWindow(
            self.catalog,
            SettingsStore(root / "settings.json"),
        )

    def tearDown(self):
        self.window.close()
        self.temp_dir.cleanup()

    def test_startup_shows_welcome_and_does_not_scan_without_consent(self):
        self.assertIs(self.window.screen_stack.currentWidget(), self.window.welcome_page)
        self.assertFalse(self.window.welcome_page.scanning)
        self.assertEqual(self.window.welcome_page.title.text(), "ВАС ПРИВЕТСТВУЕТ PIVAC BETA.")
        self.assertEqual(self.window.welcome_page.feedback.text(), "Обратная связь Telegram: VRBRO111")

    def test_supported_detection_opens_dashboard_and_shows_model(self):
        for model_id, expected_name in (
            ("quest2", "Meta Quest 2"),
            ("quest3", "Meta Quest 3"),
            ("quest3s", "Meta Quest 3S"),
        ):
            with self.subTest(model=model_id):
                self.window.screen_stack.setCurrentWidget(self.window.welcome_page)
                self.window.welcome_page.headset_detected.emit(model_id)
                self.assertIs(self.window.screen_stack.currentWidget(), self.window.main_shell)
                self.assertEqual(self.window.current_route, "home")
                self.assertIn("ready", self.window.pages)
                labels = [label.text() for label in self.window.pages["home"].findChildren(QLabel)]
                self.assertTrue(any(expected_name in text for text in labels))

    def test_language_can_be_changed_before_device_detection(self):
        self.window.welcome_page.language_requested.emit("en")
        self.assertEqual(self.window.language, "en")
        self.assertEqual(self.window.welcome_page.title.text(), "PIVAC BETA WELCOMES YOU.")
        self.assertEqual(self.window.settings.load()["language"], "en")

    def test_connection_page_can_return_to_welcome_search(self):
        self.window.welcome_page.headset_detected.emit("quest2")
        self.window._navigate("connection")
        button_text = self.catalog.text("ru", "connection.search_again")
        button = next(
            button
            for button in self.window.pages["connection"].findChildren(QPushButton)
            if button.text() == button_text
        )
        button.click()
        self.assertIs(self.window.screen_stack.currentWidget(), self.window.welcome_page)

    def test_feature_routes_have_working_controls(self):
        self.window.welcome_page.headset_detected.emit("quest2")
        card_routes = [item[4] for item in self.window.pages["home"].card_widgets]
        self.assertNotIn("connection", card_routes)
        self.assertIn("ready", card_routes)
        self.assertNotIn("setup", card_routes)
        self.assertNotIn("setup", self.window.nav_buttons)
        self.assertNotIn("setup", self.window.pages)
        self.assertIn("connection", self.window.nav_buttons)
        self.assertIsNotNone(self.window.pages["ready"].scan_panel.scan_button)
        self.assertEqual(
            self.window.pages["ready"].state_label.text(),
            self.catalog.text("ru", "ready.state_waiting"),
        )
        self.assertIsNotNone(self.window.pages["connection"].scan_panel.scan_button)
        self.assertIsNotNone(self.window.pages["diagnostics"].scan_panel.scan_button)
        self.assertFalse(self.window.pages["diagnostics"].copy_report_button.isEnabled())
        self.assertFalse(self.window.pages["install"].install_button.isEnabled())
        self.assertEqual(len(self.window.pages["community"].resource_widgets), 6)
        resource_urls = [resource[3][2] for resource in self.window.pages["community"].resource_widgets]
        self.assertIn("https://t.me/VRGamesRUS", resource_urls)
        self.assertIn("https://vrcomm.ru/", resource_urls)
        self.assertEqual(self.window.logo_label.text(), "PIVAC BETA")

    def test_dashboard_primary_action_opens_ready_page(self):
        self.window.welcome_page.headset_detected.emit("quest2")
        self.window.pages["home"].ready_button.click()
        self.assertEqual(self.window.current_route, "ready")
        self.assertIs(self.window.stack.currentWidget(), self.window.pages["ready"])

    def test_ready_page_recommends_next_action_from_device_status(self):
        self.window.welcome_page.headset_detected.emit("quest2")
        page = self.window.pages["ready"]
        page._on_scan_completed({"diagnostic": None})
        self.assertEqual(page.next_route, "connection")
        self.assertEqual(page.state_label.text(), self.catalog.text("ru", "ready.state_scan_error"))
        page._on_scan_completed({"diagnostic": make_diagnostic(
            "", "List of devices attached\nserial device model:Quest_2"
        )})
        self.assertEqual(page.next_route, "install")
        self.assertEqual(page.state_label.text(), self.catalog.text("ru", "ready.state_connected"))

        page._on_scan_completed({"diagnostic": make_diagnostic(
            "",
            "List of devices attached\nserial-2 device model:Quest_2\nserial-3 device model:Quest_3",
        )})
        self.assertEqual(page.next_route, "connection")
        self.assertEqual(page.state_label.text(), self.catalog.text("ru", "ready.state_multiple"))

    def test_dashboard_shows_current_beta_version(self):
        self.assertIn("1.0.0-beta.1", self.window.footer_version.text())
        self.assertEqual(self.window.welcome_page.brand.text(), "PIVAC BETA")
        self.assertEqual(
            self.window.windowTitle(),
            "PIVAC BETA 1.0.0-beta.1 — Personal Immersive VR Assistant & Companion",
        )

    def test_developer_pin_opens_main_menu_without_a_headset(self):
        from unittest.mock import patch

        with patch(
            "pivac.ui.main_window.QInputDialog.getText",
            return_value=("2491", True),
        ):
            self.window.welcome_page.developer_access_button.click()

        self.assertIs(self.window.screen_stack.currentWidget(), self.window.main_shell)
        self.assertEqual(self.window.current_route, "home")
        self.assertIsNone(self.window.detected_model_id)
        self.assertTrue(self.window.developer_mode)
        dashboard = self.window.pages["home"]
        self.assertEqual(
            dashboard.status_value.text(),
            self.catalog.text("ru", "dashboard.developer_status"),
        )
        self.assertIn("без Quest", dashboard.status_note.text())

    def test_invalid_developer_pin_keeps_welcome_screen(self):
        from unittest.mock import patch

        with (
            patch("pivac.ui.main_window.QInputDialog.getText", return_value=("1234", True)),
            patch("pivac.ui.main_window.QMessageBox.warning") as warning,
        ):
            self.window.welcome_page.developer_access_button.click()

        warning.assert_called_once()
        self.assertIs(self.window.screen_stack.currentWidget(), self.window.welcome_page)
        self.assertFalse(self.window.developer_mode)

    def test_language_switch_preserves_installer_state(self):
        apk = Path(self.temp_dir.name) / "sample.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("AndroidManifest.xml", b"manifest")
        page = self.window.pages["install"]
        page.apk_path = apk
        page._set_action_status("install.installing")
        self.window._set_language("en")
        self.assertIs(self.window.pages["install"], page)
        self.assertEqual(page.apk_path, apk)
        self.assertEqual(page.action_status.text(), self.catalog.text("en", "install.installing"))
        self.assertIn(self.catalog.text("en", "install.preflight_entries", count=1), page.file_status.text())
        self.assertIn(self.catalog.text("en", "install.preflight_dex", count=0), page.file_status.text())

    def test_installer_hashes_locally_and_compares_publisher_digest(self):
        apk = Path(self.temp_dir.name) / "sample.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("AndroidManifest.xml", b"manifest")
        page = self.window.pages["install"]
        page.apk_path = apk
        page._start_hashing(apk)
        while page.hash_timer.isActive():
            page._hash_next_chunk()
        expected = hashlib.sha256(apk.read_bytes()).hexdigest()
        self.assertEqual(page.hash_digest, expected)
        self.assertTrue(page.copy_hash_button.isEnabled())

        page.expected_hash.setText(expected.upper())
        page._compare_hash()
        self.assertEqual(page.compare_status.text(), self.catalog.text("ru", "install.compare_match"))
        self.window._set_language("en")
        self.assertEqual(page.compare_status.text(), self.catalog.text("en", "install.compare_match"))
        self.assertEqual(page.expected_hash.text(), expected.upper())

    def test_installer_rehashes_file_if_it_changes_after_selection(self):
        apk = Path(self.temp_dir.name) / "mutable.apk"
        apk.write_bytes(b"first APK contents")
        page = self.window.pages["install"]
        page.apk_path = apk
        page._start_hashing(apk)
        while page.hash_timer.isActive():
            page._hash_next_chunk()
        first_digest = page.hash_digest
        page.expected_hash.setText("a" * 64)

        original_stat = apk.stat()
        apk.write_bytes(b"different APK contents")
        os.utime(apk, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns + 2_000_000_000))
        page._compare_hash()
        self.assertEqual(page.expected_hash.text(), "a" * 64)
        while page.hash_timer.isActive():
            page._hash_next_chunk()

        self.assertNotEqual(page.hash_digest, first_digest)
        page._compare_hash()
        self.assertEqual(page.compare_status.text(), self.catalog.text("ru", "install.compare_mismatch"))

    def test_hash_restarts_when_file_changes_during_calculation(self):
        apk = Path(self.temp_dir.name) / "changing.apk"
        apk.write_bytes(b"APK contents for hashing")
        page = self.window.pages["install"]
        page.apk_path = apk
        page._start_hashing(apk)
        unchanged_checks = iter((False, True))
        original_check = page._hash_file_is_unchanged
        page._hash_file_is_unchanged = lambda: next(unchanged_checks)

        while page.hash_timer.isActive():
            page._hash_next_chunk()

        page._hash_file_is_unchanged = original_check
        self.assertEqual(page.hash_digest, hashlib.sha256(apk.read_bytes()).hexdigest())
        self.assertEqual(page.hash_status.text(), self.catalog.text("ru", "install.hash_ready"))

    def test_diagnostics_copy_report_excludes_device_serial(self):
        self.window.welcome_page.headset_detected.emit("quest3")
        page = self.window.pages["diagnostics"]
        diagnostic = make_diagnostic(
            "Android Debug Bridge version 1.0.41",
            "List of devices attached\nprivate-serial device model:Quest_3",
        )
        page._on_scan_completed({"diagnostic": diagnostic})
        self.assertTrue(page.copy_report_button.isEnabled())
        page.copy_report_button.click()
        report = QApplication.clipboard().text()
        self.assertIn("PIVAC — отчёт диагностики", report)
        self.assertNotIn("private-serial", report)
        self.assertEqual(page.report_feedback.text(), self.catalog.text("ru", "diagnostics.report_copied"))

    def test_installer_smart_match_warns_on_abi_mismatch(self):
        apk = Path(self.temp_dir.name) / "native.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("AndroidManifest.xml", b"manifest")
            archive.writestr("lib/arm64-v8a/libsample.so", b"native")
        page = self.window.pages["install"]
        inspection = inspect_apk(apk)
        page.pending_device_abis = ("arm64-v8a",)
        self.assertIn("PIVAC Smart Match", page._smart_match_message(inspection))
        page.pending_device_abis = ("x86",)
        mismatch = page._smart_match_message(inspection)
        self.assertIn("Предупреждение", mismatch)
        self.assertIn("arm64-v8a", mismatch)
        page.set_language("en")
        self.assertIn("Warning", page._smart_match_message(inspection))


if __name__ == "__main__":
    unittest.main()
