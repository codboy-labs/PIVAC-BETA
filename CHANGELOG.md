# Changelog

## 1.0.0-beta.1 — Beta test build

- Restored PIVAC BETA branding and the `1.0.0-beta.1` version label.
- Added a Developer access button in the lower-right corner of the cable connection welcome screen.
- The developer PIN opens the main menu without a headset and clearly marks the session as Developer mode with no Quest connected.
- The shortcut does not simulate headset detection or unlock ADB actions; connection checks and APK installation still require a real connected headset.
- Reduced the Windows bundle by excluding unused Qt modules/plugins and Android tools unrelated to ADB; kept the Windows Qt platform plugin, Russian/English catalogs, ADB, and its USB libraries.
- Added the contributor's Quest Toolbox as a translated PIVAC section: app list with confirmed uninstall, Wi-Fi ADB, OBB copy, screenshots, and device health information.
- Protected the app list and Wi-Fi helpers with input validation; uninstall rechecks that the same Quest is still connected after confirmation.
- Added detailed localized ADB install-error messages and corrected the battery-temperature health hint.
