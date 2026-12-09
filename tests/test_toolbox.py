import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.toolbox import (
    apps,
    common,
    device_info,
    install_errors,
    obb,
    screenshot,
    wireless,
)
from pivac.modules.toolbox.toolbox_page import ToolboxPage


class ToolboxHelpersTests(unittest.TestCase):
    def test_validate_serial_and_package(self):
        self.assertEqual(common.validate_serial("1WMHH12345"), "1WMHH12345")
        for bad_serial in ("", "-s", "serial with space", "line1\nline2"):
            with self.subTest(serial=bad_serial), self.assertRaises(ValueError):
                common.validate_serial(bad_serial)

        self.assertEqual(common.validate_package("com.studio.vr_game2"), "com.studio.vr_game2")
        for bad_pkg in ("", "singleword", "1bad.start", "com.bad-dash.app", "com..empty"):
            with self.subTest(package=bad_pkg), self.assertRaises(ValueError):
                common.validate_package(bad_pkg)

    def test_apps_parsing_and_system_package_protection(self):
        raw = (
            "package:com.studio.BeatGame\n"
            "package:com.alpha.tool\n"
            "package:invalid_name\n"
            "unrelated line\n"
        )
        self.assertEqual(apps.parse_package_list(raw), ("com.alpha.tool", "com.studio.BeatGame"))
        self.assertTrue(apps.is_protected_package("com.oculus.vrshell"))
        self.assertTrue(apps.is_protected_package("com.meta.horizon"))
        self.assertTrue(apps.is_protected_package("com.android.settings"))
        self.assertFalse(apps.is_protected_package("com.indie.vrapp"))

        with self.assertRaises(ValueError):
            apps.build_uninstall_arguments("QuestSerial", "com.oculus.browser")
        self.assertEqual(
            apps.build_uninstall_arguments("QuestSerial", "com.indie.vrapp"),
            ["-s", "QuestSerial", "uninstall", "com.indie.vrapp"],
        )
        self.assertTrue(apps.uninstall_succeeded("Success\n"))
        self.assertFalse(apps.uninstall_succeeded("Failure [DELETE_FAILED_INTERNAL_ERROR]"))

    def test_device_info_parsers_and_health_hints(self):
        battery = device_info.parse_battery_details(
            "Current Battery Service state:\n  status: 3\n  level: 15\n  temperature: 412\n"
        )
        self.assertEqual(battery.level, 15)
        self.assertAlmostEqual(battery.temperature_c or 0.0, 41.2)
        self.assertFalse(battery.charging)

        mem = device_info.parse_meminfo("MemTotal:        8000000 kB\nMemAvailable:    3500000 kB\n")
        self.assertEqual(mem.total_bytes, 8_000_000 * 1024)
        self.assertEqual(mem.available_bytes, 3_500_000 * 1024)

        storage = device_info.parse_storage(
            "Filesystem 1K-blocks Used Available Use% Mounted on\n"
            "/dev/block/dm-5 60000000 57000000 3000000 95% /data\n"
        )
        self.assertIsNotNone(storage)
        assert storage is not None
        self.assertEqual(storage.used_percent, 95)

        hints = device_info.health_hints(battery, storage)
        self.assertEqual(hints, ("low_battery", "hot_battery", "low_storage"))

    def test_install_error_classifier(self):
        ok = install_errors.classify_install_output("Performing Streamed Install\nSuccess\n")
        self.assertTrue(ok.success)
        self.assertEqual(ok.message_key, "install.success")

        downgrade = install_errors.classify_install_output(
            "adb: failed to install app.apk: Failure [INSTALL_FAILED_VERSION_DOWNGRADE]"
        )
        self.assertFalse(downgrade.success)
        self.assertEqual(downgrade.message_key, "install.error.version_downgrade")

        offline = install_errors.classify_install_output("adb: error: device offline")
        self.assertEqual(offline.message_key, "install.error.offline")

    def test_obb_filename_validation_and_push_arguments(self):
        kind, version, pkg = obb.parse_obb_filename("main.42.com.studio.vrgame.obb")
        self.assertEqual((kind, version, pkg), ("main", 42, "com.studio.vrgame"))
        for bad_name in ("data.obb", "main.abc.com.studio.game.obb", "extra.1.com.studio.game.obb"):
            with self.subTest(name=bad_name), self.assertRaises(ValueError):
                obb.parse_obb_filename(bad_name)

        self.assertEqual(
            obb.build_obb_mkdir_arguments("QuestSerial", "com.studio.vrgame"),
            ["-s", "QuestSerial", "shell", "mkdir", "-p", "/sdcard/Android/obb/com.studio.vrgame"],
        )
        self.assertEqual(
            obb.build_obb_push_arguments("QuestSerial", "/tmp/patch.7.com.studio.vrgame.obb"),
            [
                "-s",
                "QuestSerial",
                "push",
                str(Path("/tmp/patch.7.com.studio.vrgame.obb")),
                "/sdcard/Android/obb/com.studio.vrgame/patch.7.com.studio.vrgame.obb",
            ],
        )
        self.assertTrue(obb.push_succeeded("1 file pushed, 0 skipped."))

    def test_screenshot_png_signature(self):
        self.assertTrue(screenshot.looks_like_png(b"\x89PNG\r\n\x1a\npayload"))
        self.assertFalse(screenshot.looks_like_png(b"error: device unauthorized"))

    def test_wireless_lan_only_validation(self):
        ip_out = "3: wlan0: <BROADCAST,MULTICAST,UP> mtu 1500\n    inet 192.168.1.44/24 brd 192.168.1.255 scope global wlan0\n"
        self.assertEqual(wireless.parse_wifi_ip(ip_out), "192.168.1.44")
        public_out = "    inet 8.8.8.8/24 scope global wlan0\n"
        self.assertIsNone(wireless.parse_wifi_ip(public_out))

        self.assertEqual(wireless.validate_endpoint("10.0.0.15", 5555), "10.0.0.15:5555")
        for unsafe_host in ("8.8.8.8", "127.0.0.1", "169.254.1.10", "not-an-ip"):
            with self.subTest(host=unsafe_host), self.assertRaises(ValueError):
                wireless.validate_endpoint(unsafe_host)
        with self.assertRaises(ValueError):
            wireless.validate_endpoint("192.168.1.10", 80)

        self.assertEqual(wireless.parse_connect_result("connected to 192.168.1.44:5555"), "connected")
        self.assertEqual(wireless.parse_connect_result("already connected to 192.168.1.44:5555"), "already_connected")
        self.assertEqual(wireless.parse_connect_result("cannot connect to 192.168.1.44:5555: Connection refused"), "refused")


class ToolboxPageUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.catalog = TranslationCatalog()

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.settings = SettingsStore(Path(self.temp_dir.name) / "settings.json")
        self.page = ToolboxPage(self.catalog, "ru", self.settings)

    def tearDown(self):
        self.page.close()
        self.temp_dir.cleanup()

    def test_wireless_buttons_enable_live_on_ip_input(self):
        self.assertFalse(self.page.wireless_connect_button.isEnabled())
        self.assertFalse(self.page.wireless_disconnect_button.isEnabled())
        self.page.wireless_ip_edit.setText("192.168.1.25")
        self.assertTrue(self.page.wireless_connect_button.isEnabled())
        self.assertTrue(self.page.wireless_disconnect_button.isEnabled())
        self.page.wireless_ip_edit.clear()
        self.assertFalse(self.page.wireless_connect_button.isEnabled())
        self.assertFalse(self.page.wireless_disconnect_button.isEnabled())

    def test_obb_copy_button_uses_short_action_label(self):
        for lang in ("ru", "en"):
            self.page.set_language(lang)
            self.assertLess(len(self.page.obb_copy_button.text()), 35)
            self.assertEqual(
                self.page.obb_copy_button.text(),
                self.catalog.text(lang, "toolbox.obb.copy_button"),
            )


if __name__ == "__main__":
    unittest.main()
