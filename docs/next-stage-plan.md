# PIVAC BETA — 1.0.0-beta.1 test plan

## Beta test build

- Quest 2/3/3S detection after an explicit scan.
- `PIVAC Ready`: headset status, health facts, and a suggested next action.
- Read-only ADB readings for battery, free `/data` space, and Android version.
- Diagnostics with a shareable report that omits the headset serial and ADB path.
- APK archive inspection, native ABI comparison, and local SHA-256 verification against a user-provided hash.
- APK installation after a separate confirmation.
- RU/EN localization and verified community resources.
- Developer access from the welcome screen with a developer PIN; it opens the menu without a headset and clearly indicates that no Quest is connected.

Developer access is a UI preview only. It does not simulate a headset, run ADB, or allow installation without an authorized Quest.

## Before public 1.0.0

1. Validate USB detection, health readings, ADB authorization, and APK installation on Quest 2/3/3S hardware.
2. Verify the one-file build on Windows 10 and Windows 11.
3. Review RU/EN text, privacy-safe reports, and APK inspection limits.
4. Prepare release notes, screenshots, and install instructions after the founder's five-installation milestone.

PIVAC does not count installations or report them. Connection checks use read-only ADB commands. APK installation is device-changing and requires explicit confirmation. ABI comparison does not guarantee compatibility. A matching SHA-256 confirms the file matches the supplied value, not that the APK or its source is safe.
