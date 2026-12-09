# -*- mode: python ; coding: utf-8 -*-

from pathlib import PureWindowsPath


# PIVAC uses Qt Widgets only. Keep the Qt runtime small by excluding optional
# QML, PDF, SVG, OpenGL, virtual-keyboard, image, and non-Windows platform plugins.
def _basename(destination):
    return PureWindowsPath(destination.replace("/", "\\")).name.lower()


qt_optional_binaries = {
    "opengl32sw.dll",
    "qt6opengl.dll",
    "qt6pdf.dll",
    "qt6qml.dll",
    "qt6qmlmeta.dll",
    "qt6qmlmodels.dll",
    "qt6qmlworkerscript.dll",
    "qt6quick.dll",
    "qt6svg.dll",
    "qt6virtualkeyboard.dll",
    "libcrypto-3.dll",
    "libssl-3.dll",
    "qcertonlybackend.dll",
    "qdirect2d.dll",
    "qgif.dll",
    "qicns.dll",
    "qico.dll",
    "qjpeg.dll",
    "qmodernwindowsstyle.dll",
    "qnetworklistmanager.dll",
    "qoffscreen.dll",
    "qopensslbackend.dll",
    "qpdf.dll",
    "qsvg.dll",
    "qsvgicon.dll",
    "qtga.dll",
    "qtiff.dll",
    "qtuiotouchplugin.dll",
    "qtvirtualkeyboardplugin.dll",
    "qwbmp.dll",
    "qwebp.dll",
}


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('pivac/localization/translations', 'pivac/localization/translations'),
        ('platform-tools/adb.exe', 'platform-tools'),
        ('platform-tools/AdbWinApi.dll', 'platform-tools'),
        ('platform-tools/AdbWinUsbApi.dll', 'platform-tools'),
        ('platform-tools/NOTICE.txt', 'platform-tools'),
        ('platform-tools/source.properties', 'platform-tools'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PySide6.QtOpenGL',
        'PySide6.QtPdf',
        'PySide6.QtQml',
        'PySide6.QtQuick',
        'PySide6.QtSvg',
        'PySide6.QtVirtualKeyboard',
    ],
    noarchive=False,
    optimize=0,
)

# PyInstaller's PySide6 hook collects optional Qt libraries and every plugin.
# PIVAC only needs the Windows platform plugin and the Windows TLS backend.
a.binaries = [
    entry for entry in a.binaries
    if _basename(entry[0]) not in qt_optional_binaries
    and ("\\plugins\\" not in entry[0].lower() or _basename(entry[0]) in {"qwindows.dll", "qschannelbackend.dll"})
]
a.datas = [
    entry for entry in a.datas
    if "\\pyside6\\translations\\" not in entry[0].lower()
    and "/pyside6/translations/" not in entry[0].lower()
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='PIVAC.BETA',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
