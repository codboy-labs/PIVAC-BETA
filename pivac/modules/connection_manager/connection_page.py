"""USB connection status and guided Wi-Fi resources."""

from __future__ import annotations

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.scan_panel import DeviceScanPanel


VRHOTSPOT_URL = "https://github.com/josethevrtech/VRhotspot"


class ConnectionPage(QWidget):
    navigate = Signal(str)

    navigate = Signal(str)

    def __init__(
        self,
        catalog: TranslationCatalog,
        language: str,
        settings: SettingsStore,
    ) -> None:
        super().__init__()
        self.catalog = catalog
        self.language = language
        self.settings = settings
        self._build()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 20)
        layout.setSpacing(16)
        intro = QVBoxLayout()
        intro.setSpacing(7)
        self.eyebrow = QLabel(self.t("feature.connection.eyebrow"), objectName="Eyebrow")
        self.title = QLabel(self.t("feature.connection.title"), objectName="HeroTitle")
        self.title.setWordWrap(True)
        self.description = QLabel(self.t("feature.connection.description"), objectName="HeroCopy")
        self.description.setWordWrap(True)
        intro.addWidget(self.eyebrow)
        intro.addWidget(self.title)
        intro.addWidget(self.description)
        layout.addLayout(intro)

        self.scan_panel = DeviceScanPanel(self.catalog, self.language, self.settings)
        layout.addWidget(self.scan_panel)

        wifi = QFrame(objectName="HeroCard")
        wifi_layout = QVBoxLayout(wifi)
        wifi_layout.setContentsMargins(20, 18, 20, 18)
        wifi_layout.setSpacing(10)
        self.wifi_title = QLabel(self.t("connection.wifi_title"), objectName="CardTitle")
        self.wifi_copy = QLabel(self.t("connection.wifi_copy"), objectName="CardCopy")
        self.wifi_copy.setWordWrap(True)
        wifi_layout.addWidget(self.wifi_title)
        wifi_layout.addWidget(self.wifi_copy)
        self.hotspot_button = QPushButton(self.t("community.open_vrhotspot"))
        self.hotspot_button.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(VRHOTSPOT_URL)))
        wifi_layout.addWidget(self.hotspot_button, 0)
        layout.addWidget(wifi)
        self.search_again_button = QPushButton(self.t("connection.search_again"))
        self.search_again_button.clicked.connect(lambda: self.navigate.emit("welcome"))
        layout.addWidget(self.search_again_button, 0)
        layout.addStretch(1)

    def set_language(self, language: str) -> None:
        self.language = language
        self.scan_panel.set_language(language)
        self.eyebrow.setText(self.t("feature.connection.eyebrow"))
        self.title.setText(self.t("feature.connection.title"))
        self.description.setText(self.t("feature.connection.description"))
        self.wifi_title.setText(self.t("connection.wifi_title"))
        self.wifi_copy.setText(self.t("connection.wifi_copy"))
        self.hotspot_button.setText(self.t("community.open_vrhotspot"))
        self.search_again_button.setText(self.t("connection.search_again"))
