import tempfile
import unittest
from pathlib import Path

from pivac.modules.connection_manager.device_detection import (
    DeviceScanStatus,
    classify_adb_devices,
    find_adb,
    identify_quest_model,
    parse_adb_devices,
)


class DeviceDetectionTests(unittest.TestCase):
    def test_recognizes_supported_model_variants(self):
        variants = {
            "Quest_2": "quest2",
            "Meta Quest 2": "quest2",
            "Quest_3": "quest3",
            "Quest3": "quest3",
            "Quest_3S": "quest3s",
            "Meta Quest 3S": "quest3s",
        }
        for value, expected in variants.items():
            with self.subTest(value=value):
                self.assertEqual(identify_quest_model(value), expected)

    def test_does_not_match_unsupported_or_partial_models(self):
        for value in ("Quest Pro", "Quest", "Quest 30", "Android SDK built for x86"):
            with self.subTest(value=value):
                self.assertIsNone(identify_quest_model(value))

    def test_parses_device_state_and_attributes(self):
        output = """List of devices attached
R58M001 device product:eureka model:Quest_3 device:eureka transport_id:5
"""
        devices = parse_adb_devices(output)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].serial, "R58M001")
        self.assertEqual(devices[0].state, "device")
        self.assertEqual(devices[0].model, "Quest_3")
        self.assertEqual(devices[0].product, "eureka")

    def test_recognizes_supported_headsets_only_when_authorized(self):
        cases = (
            ("usb-1 device product:hollywood model:Quest_2", "quest2"),
            ("usb-1 device product:eureka model:Quest_3", "quest3"),
            ("usb-1 device product:metapod model:Quest_3S", "quest3s"),
        )
        for row, expected in cases:
            with self.subTest(model=expected):
                result = classify_adb_devices(f"List of devices attached\n{row}\n")
                self.assertEqual(result.status, DeviceScanStatus.SUPPORTED)
                self.assertEqual(result.model_id, expected)

        unauthorized = classify_adb_devices("List of devices attached\nusb-1 unauthorized\n")
        self.assertEqual(unauthorized.status, DeviceScanStatus.UNAUTHORIZED)

    def test_unknown_and_offline_devices_are_not_accepted(self):
        unsupported = classify_adb_devices(
            "List of devices attached\nphone-1 device model:Pixel_8\n"
        )
        offline = classify_adb_devices(
            "List of devices attached\nusb-1 offline model:Quest_3\n"
        )
        self.assertEqual(unsupported.status, DeviceScanStatus.UNSUPPORTED)
        self.assertEqual(offline.status, DeviceScanStatus.OFFLINE)

    def test_empty_adb_output_means_no_device(self):
        self.assertEqual(classify_adb_devices("").status, DeviceScanStatus.NO_DEVICE)

    def test_finds_adb_in_android_sdk_root_and_prefers_configured_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sdk_adb = root / "sdk" / "platform-tools" / "adb.exe"
            custom_adb = root / "custom" / "adb.exe"
            bundled_adb = root / "meipass" / "platform-tools" / "adb.exe"
            sdk_adb.parent.mkdir(parents=True)
            custom_adb.parent.mkdir(parents=True)
            bundled_adb.parent.mkdir(parents=True)
            sdk_adb.write_bytes(b"test placeholder")
            custom_adb.write_bytes(b"test placeholder")
            bundled_adb.write_bytes(b"test placeholder")
            from_sdk = find_adb(environ={"ANDROID_SDK_ROOT": str(sdk_adb.parents[1]), "PATH": ""})
            configured = find_adb(str(custom_adb), {"PATH": ""})
            self.assertEqual(from_sdk, sdk_adb.resolve())
            self.assertEqual(configured, custom_adb.resolve())

            from unittest.mock import patch

            with patch("pivac.modules.connection_manager.device_detection.sys._MEIPASS", str(root / "meipass"), create=True):
                found_meipass = find_adb(environ={"PATH": "", "LOCALAPPDATA": str(root / "empty")})
                # Either user SDK doesn't exist and _MEIPASS is picked before repo fallback
                self.assertEqual(found_meipass, bundled_adb.resolve())


if __name__ == "__main__":
    unittest.main()
