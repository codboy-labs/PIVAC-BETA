"""One-screen Quest readiness check with a context-aware next action."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.device_detection import (
    DeviceScanStatus,
    identify_quest_model,
)
from pivac.modules.connection_manager.scan_panel import DeviceScanPanel
from pivac.modules.troubleshooting.diagnostics import AdbDiagnostic


class QuestReadyPage(QWidget):
    """Show factual device health and choose one useful next section."""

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
        self.diagnostic: AdbDiagnostic | None = None
        self.state_key = "ready.state_waiting"
        self.recommendation_key = "ready.recommendation_waiting"
        self.next_route = "connection"
        self._build(settings)

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self, settings: SettingsStore) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 20)
        layout.setSpacing(16)
        self.eyebrow = QLabel(objectName="Eyebrow")
        self.title = QLabel(objectName="HeroTitle")
        self.title.setWordWrap(True)
        self.description = QLabel(objectName="HeroCopy")
        self.description.setWordWrap(True)
        layout.addWidget(self.eyebrow)
        layout.addWidget(self.title)
        layout.addWidget(self.description)

        self.scan_panel = DeviceScanPanel(self.catalog, self.language, settings)
        self.scan_panel.scan_completed.connect(self._on_scan_completed)
        layout.addWidget(self.scan_panel)

        card = QFrame(objectName="HeroCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(10)
        self.state_label = QLabel(objectName="CardTitle")
        self.state_label.setWordWrap(True)
        self.recommendation_label = QLabel(objectName="CardCopy")
        self.recommendation_label.setWordWrap(True)
        self.next_button = QPushButton(objectName="PrimaryButton")
        self.next_button.clicked.connect(lambda: self.navigate.emit(self.next_route))
        card_layout.addWidget(self.state_label)
        card_layout.addWidget(self.recommendation_label)
        card_layout.addWidget(self.next_button, 0)
        layout.addWidget(card)
        self.privacy_note = QLabel(objectName="Muted")
        self.privacy_note.setWordWrap(True)
        layout.addWidget(self.privacy_note)
        layout.addStretch(1)
        self.set_language(self.language)

    def _on_scan_completed(self, result: object) -> None:
        diagnostic = result.get("diagnostic") if isinstance(result, dict) else None
        self.diagnostic = diagnostic if isinstance(diagnostic, AdbDiagnostic) else None
        if self.diagnostic is None:
            self.state_key = "ready.state_scan_error"
            self.recommendation_key = "ready.recommendation_scan_error"
            self.next_route = "connection"
        elif self._supported_quest_count() > 1:
            self.state_key = "ready.state_multiple"
            self.recommendation_key = "ready.recommendation_multiple"
            self.next_route = "connection"
        elif self.diagnostic.scan.status == DeviceScanStatus.SUPPORTED:
            self.state_key = "ready.state_connected"
            self.recommendation_key = "ready.recommendation_connected"
            self.next_route = "install"
        elif self.diagnostic.scan.status == DeviceScanStatus.UNAUTHORIZED:
            self.state_key = "ready.state_unauthorized"
            self.recommendation_key = "ready.recommendation_unauthorized"
            self.next_route = "connection"
        else:
            self.state_key = "ready.state_not_ready"
            self.recommendation_key = "ready.recommendation_not_ready"
            self.next_route = "connection"
        self.set_language(self.language)

    def _supported_quest_count(self) -> int:
        if self.diagnostic is None:
            return 0
        return sum(
            device.state == "device" and bool(identify_quest_model(device.model))
            for device in self.diagnostic.devices
        )

    def set_language(self, language: str) -> None:
        self.language = language
        self.scan_panel.set_language(language)
        self.eyebrow.setText(self.t("feature.ready.eyebrow"))
        self.title.setText(self.t("feature.ready.title"))
        self.description.setText(self.t("feature.ready.description"))
        self.state_label.setText(self.t(self.state_key))
        self.recommendation_label.setText(self.t(self.recommendation_key))
        self.next_button.setText(self.t("ready.next_action"))
        self.privacy_note.setText(self.t("ready.read_only_note"))
