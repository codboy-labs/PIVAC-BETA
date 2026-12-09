<p align="center">
  <img src="assets/pivac-banner.svg" alt="PIVAC BETA — Personal Immersive VR Assistant & Companion" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/codboy-labs/PIVAC-BETA/releases/tag/v1.0.0-beta.1">⬇️ Download PIVAC.BETA.exe · Beta 1.0.0</a>
  &nbsp;•&nbsp; 🪟 Windows 10/11
  &nbsp;•&nbsp; 🎮 Meta Quest 2 / 3 / 3S
  &nbsp;•&nbsp; 🌐 English / Русский
</p>

<p align="center">🇬🇧 English &nbsp;|&nbsp; <a href="README.md">🇷🇺 Русский</a></p>

# PIVAC BETA

**Personal Immersive VR Assistant & Companion** — an assistant for Meta Quest 2, Quest 3, and Quest 3S owners.

Version: **1.0.0-beta.1**. This single-file Windows 10/11 application bundles ADB and its USB libraries, with an interface in English and Russian.

## 🚀 Getting started

Download [PIVAC.BETA.exe from the 1.0.0-beta.1 release](https://github.com/codboy-labs/PIVAC-BETA/releases/download/v1.0.0-beta.1/PIVAC.BETA.exe) and open it. Python and a separate ADB installation are not required.

To view the main menu without a headset, click **Developer Access** in the lower-right corner of the start screen and enter PIN **2491**. In this mode, PIVAC clearly indicates that no Quest is connected. ADB checks and app installation still require a real, connected headset.

## ✨ Features

- PIVAC Ready shows Quest connection status, battery, free space, and Android version.
- Diagnostics for ADB and the connected headset, with a report that omits the serial number and ADB path.
- APK checks, Quest architecture comparison, and local SHA-256 verification.
- APK installation only after a separate user confirmation.
- Quest tools: list user apps and confirm before uninstalling; use Wi-Fi ADB; copy selected OBB files; view screenshots and battery, memory, and storage information.
- Communities and verified links.

## 🔐 Security and limitations

APK checks do not prove that an app is safe. A matching SHA-256 only confirms that a file matches the supplied hash. Testing with a physical headset is required to confirm ADB and installation work.

Uninstalling apps, enabling Wi-Fi ADB, and copying OBB files each require separate confirmation. The new tools are designed for a connected and authorized Quest 2, Quest 3, or Quest 3S.

## 🧪 Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 🛠️ Rebuilding the EXE

The build uses `PIVAC BETA.spec`. The EXE includes the Qt Widgets components required by the interface and ADB files; unused Qt modules and Android utilities are excluded.

```powershell
python -m PyInstaller --noconfirm --clean "PIVAC BETA.spec"
```

## ⚖️ License

The MIT license in [LICENSE](LICENSE) applies to PIVAC code and documentation, except for components with their own terms. Before reusing files, review the [third-party component and license scope notes](THIRD-PARTY-NOTICES.md).
