# PIVAC BETA — 1.0.0-beta.1 module status

## Included in the beta test build

- Bilingual desktop interface for Windows 10/11.
- Read-only Quest 2/3/3S discovery when the user starts a scan.
- `PIVAC Ready` shows the scan result, factual health readings, and a suggested next action.
- Connection checks read battery, `/data` free space, and Android version only after a click and only for one authorized supported Quest.
- Diagnostics offers localized recovery guidance and a shareable report that excludes the device serial and ADB path.
- APK picker checks extension, size, ZIP directory, entry count, non-empty `AndroidManifest.xml`, DEX count, and native ABI directories.
- Smart Match compares APK native ABI directories with the selected Quest's reported ABI list before installation confirmation.
- Verify calculates the selected APK's SHA-256 locally, lets the user copy it, and compares it with a publisher-provided hash. The file is not uploaded.
- APK installation requires one online supported Quest and a separate confirmation dialog.
- `Quest tools` (`Toolbox`) provides third-party app listing and confirmed uninstall (blocking system/Meta packages and re-verifying the Quest serial), local-LAN Wi-Fi ADB enable/connect/disconnect, confirmed `.obb` folder creation and file push, PNG screenshots via `adb exec-out`, and extended battery/RAM/storage/SDK diagnostics with temperature and storage hints.
- Developer access opens the main menu without a headset and labels the session as not connected.
- Community directory opens verified resources after a click and supports user-added links.

## Validation still needed

1. Validate health readings, ADB authorization, and APK installation on physical Quest 2/3/3S hardware.
2. Verify the packaged app on Windows 10 and Windows 11.
3. Confirm public community links before announcements.

## Safety boundaries

PIVAC does not collect credentials, automatically download APKs, or open links during startup. Developer access is for reviewing the interface; it does not pretend a Quest is attached. Connection health and diagnostics run read-only ADB commands. APK installation requires explicit confirmation. APK preflight does not validate signatures or scan for malware. ABI matching does not guarantee full compatibility. A matching SHA-256 only confirms that the selected file matches the supplied hash.
