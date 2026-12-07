import tempfile
import unittest
import zipfile
from pathlib import Path

from pivac.modules.installation_assistant.apk import (
    build_device_abi_query_arguments,
    build_install_arguments,
    compare_apk_abis,
    compare_sha256,
    inspect_apk,
    parse_device_abis,
)


class ApkInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_accepts_zip_apk_with_nonempty_android_manifest(self):
        apk = self.root / "sample.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("AndroidManifest.xml", b"binary-manifest")
            archive.writestr("classes.dex", b"dex")
        result = inspect_apk(apk)
        self.assertTrue(result.valid)
        self.assertEqual(result.reason, "ok")
        self.assertGreater(result.size_bytes, 0)

    def test_reports_archive_contents_and_native_abis_without_claiming_compatibility(self):
        apk = self.root / "native-app.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("AndroidManifest.xml", b"binary-manifest")
            archive.writestr("classes.dex", b"dex")
            archive.writestr("classes2.dex", b"dex2")
            archive.writestr("lib/arm64-v8a/libsample.so", b"native")
            archive.writestr("lib/x86/libsample.so", b"native")
        result = inspect_apk(apk)
        self.assertTrue(result.valid)
        self.assertEqual(result.entry_count, 5)
        self.assertEqual(result.dex_count, 2)
        self.assertEqual(result.native_abis, ("arm64-v8a", "x86"))

    def test_smart_match_compares_apk_architectures_with_quest(self):
        device_abis = parse_device_abis("arm64-v8a,armeabi-v7a,armeabi\n")
        self.assertIn("arm64-v8a", device_abis)
        self.assertEqual(
            compare_apk_abis(("arm64-v8a", "x86"), device_abis).status,
            "match",
        )
        mismatch = compare_apk_abis(("x86",), device_abis)
        self.assertEqual(mismatch.status, "mismatch")
        self.assertEqual(mismatch.matching_abis, ())
        self.assertEqual(compare_apk_abis((), device_abis).status, "no_native_code")
        self.assertEqual(compare_apk_abis(("arm64-v8a",), ()).status, "unknown")
        self.assertEqual(parse_device_abis("arm64-v8a;reboot"), ())

    def test_device_abi_query_is_read_only_and_targets_one_serial(self):
        self.assertEqual(
            build_device_abi_query_arguments("quest-serial"),
            ["-s", "quest-serial", "shell", "getprop", "ro.product.cpu.abilist"],
        )
        with self.assertRaises(ValueError):
            build_device_abi_query_arguments("bad serial")

    def test_rejects_non_apk_and_missing_manifest(self):
        text = self.root / "sample.txt"
        text.write_text("not an apk", encoding="utf-8")
        self.assertEqual(inspect_apk(text).reason, "extension")

        apk = self.root / "no-manifest.apk"
        with zipfile.ZipFile(apk, "w") as archive:
            archive.writestr("classes.dex", b"dex")
        self.assertEqual(inspect_apk(apk).reason, "manifest")

    def test_rejects_empty_and_corrupt_archives(self):
        empty = self.root / "empty.apk"
        empty.touch()
        self.assertEqual(inspect_apk(empty).reason, "empty")

        broken = self.root / "broken.apk"
        broken.write_bytes(b"not a zip")
        self.assertEqual(inspect_apk(broken).reason, "invalid_archive")

    def test_install_arguments_preserve_spaces_as_one_argument(self):
        path = self.root / "trusted app.apk"
        args = build_install_arguments("192.168.1.20:5555", path)
        self.assertEqual(args, ["-s", "192.168.1.20:5555", "install", str(path)])

    def test_install_arguments_reject_invalid_serial(self):
        with self.assertRaises(ValueError):
            build_install_arguments("bad serial", "game.apk")

    def test_sha256_comparison_validates_digest_and_detects_match(self):
        digest = "a" * 64
        self.assertEqual(compare_sha256(f"  {digest.upper()}  ", digest), "match")
        self.assertEqual(compare_sha256("b" * 64, digest), "mismatch")
        self.assertEqual(compare_sha256("abc", digest), "invalid")
        self.assertEqual(compare_sha256("a" * 64, "not ready"), "not_ready")


if __name__ == "__main__":
    unittest.main()
