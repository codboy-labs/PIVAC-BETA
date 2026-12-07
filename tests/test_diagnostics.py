import unittest

from pivac.modules.connection_manager.device_detection import DeviceScanStatus
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.troubleshooting.diagnostics import (
    QuestHealth,
    build_health_check_arguments,
    format_diagnostic_report,
    make_diagnostic,
    parse_android_version,
    parse_battery_level,
    parse_data_available_bytes,
)


class AdbDiagnosticTests(unittest.TestCase):
    def test_summarizes_adb_version_and_authorized_quest(self):
        result = make_diagnostic(
            "Android Debug Bridge version 1.0.41\nVersion 35.0.2-12147458",
            "List of devices attached\n1WMHH12345 device product:hollywood model:Quest_3S device:hollywood",
        )
        self.assertEqual(result.version, "Android Debug Bridge version 1.0.41")
        self.assertEqual(result.scan.status, DeviceScanStatus.SUPPORTED)
        self.assertEqual(result.scan.model_id, "quest3s")
        self.assertEqual(result.devices[0].serial, "1WMHH12345")

    def test_reports_unauthorized_and_empty_device_states(self):
        unauthorized = make_diagnostic("", "List of devices attached\nserial unauthorized")
        empty = make_diagnostic("", "List of devices attached\n")
        self.assertEqual(unauthorized.scan.status, DeviceScanStatus.UNAUTHORIZED)
        self.assertEqual(empty.scan.status, DeviceScanStatus.NO_DEVICE)

    def test_parses_read_only_quest_health_values(self):
        battery = "Current Battery Service state:\n  AC powered: false\n  level: 76\n"
        storage = (
            "Filesystem 1K-blocks Used Available Use% Mounted on\n"
            "/dev/block/dm-3 100000 25000 75000 25% /data\n"
        )
        self.assertEqual(parse_battery_level(battery), 76)
        self.assertEqual(parse_data_available_bytes(storage), 75_000 * 1024)
        self.assertEqual(parse_android_version("\n15\n"), "15")
        self.assertIsNone(parse_battery_level("level: unknown"))
        self.assertIsNone(parse_data_available_bytes("no data mount"))

    def test_health_commands_are_targeted_and_read_only(self):
        self.assertEqual(
            build_health_check_arguments("quest-serial", "battery"),
            ["-s", "quest-serial", "shell", "dumpsys", "battery"],
        )
        self.assertEqual(
            build_health_check_arguments("quest-serial", "storage"),
            ["-s", "quest-serial", "shell", "df", "-k", "/data"],
        )
        with self.assertRaises(ValueError):
            build_health_check_arguments("bad serial", "battery")
        with self.assertRaises(ValueError):
            build_health_check_arguments("quest-serial", "install")

    def test_shareable_report_omits_serial_and_contains_health(self):
        diagnostic = make_diagnostic(
            "Android Debug Bridge version 1.0.41",
            "List of devices attached\nprivate-serial-123 device model:Quest_3 product:hollywood",
        )
        diagnostic = diagnostic.__class__(
            diagnostic.version,
            diagnostic.devices,
            diagnostic.scan,
            QuestHealth(76, 8 * 1024**3, "15"),
        )
        catalog = TranslationCatalog()
        report = format_diagnostic_report(
            diagnostic,
            lambda key, **values: catalog.text("ru", key, **values),
        )
        self.assertIn("Meta Quest 3", report)
        self.assertIn("76%", report)
        self.assertIn("8.0 ГБ", report)
        self.assertIn("Android: 15", report)
        self.assertNotIn("private-serial-123", report)


if __name__ == "__main__":
    unittest.main()
