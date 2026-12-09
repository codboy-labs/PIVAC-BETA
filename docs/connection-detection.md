# USB headset discovery

## Startup flow

PIVAC opens on the welcome screen. The user starts scanning explicitly. PIVAC then runs the read-only command `adb devices -l` every 2.5 seconds until the scan is stopped or a supported headset is recognized. It opens the main menu only for an authorized ADB entry whose `model` field identifies a Meta Quest 2, Quest 3, or Quest 3S.

The scanner does not install applications, change headset settings, accept USB debugging prompts, or save device serial numbers. It stops after recognition. Use the Connection page to return to the welcome screen and scan again.

## ADB lookup

PIVAC checks a saved `adb.exe` path, `PATH`, `ANDROID_SDK_ROOT`, `ANDROID_HOME`, and the default Android SDK folder under the user's local app data, then the project-local `platform-tools/adb.exe`. If no copy is found, the user can select the executable. PIVAC does not download or install ADB.

## States shown to the user

- No device: check the data cable and USB port.
- Unauthorized: approve the USB debugging prompt inside the headset.
- Offline: reconnect the cable and wake the headset.
- Unsupported model: remain on the welcome screen.
- Supported and authorized: open the main menu and show the recognized model.

## Limits

Detection uses the model description returned by ADB. Parser tests cover the common values `Quest_2`, `Quest_3`, and `Quest_3S`; no physical headset was available for hardware validation in this iteration. Connection and Diagnostics pages can repeat the read-only version/device-list check on demand. - Automated Wi-Fi pairing (Android 11+ QR/pairing code) is not part of this release; manual local Wi-Fi ADB (`adb tcpip 5555` + `adb connect`) is available in the **Quest tools** (`Toolbox`) section after a one-time USB authorization.
