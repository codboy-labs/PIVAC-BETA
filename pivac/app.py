"""Application bootstrap."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.ui.main_window import MainWindow
from pivac.ui.theme import APP_STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("PIVAC BETA")
    app.setOrganizationName("PIVAC")
    app.setApplicationVersion("1.0.0-beta.1")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    settings = SettingsStore()
    try:
        catalog = TranslationCatalog()
    except (OSError, ValueError) as error:
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.critical(
            None,
            "PIVAC could not start / Ошибка запуска PIVAC",
            f"Translation catalog error: {error}",
        )
        return 1
    window = MainWindow(catalog=catalog, settings=settings)
    window.show()
    return app.exec()
