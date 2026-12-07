"""Interactive, read-only ADB diagnostics and localized recovery guidance."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QVBoxLayout, QWidget

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.scan_panel import DeviceScanPanel
from pivac.modules.troubleshooting.diagnostics import (
    AdbDiagnostic,
    format_diagnostic_report,
)


class DiagnosticsPage(QWidget):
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
        self.latest_diagnostic: AdbDiagnostic | None = None
        self.report_feedback_key = "diagnostics.report_not_copied"
        self._build()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 20)
        layout.setSpacing(15)
        self.eyebrow = QLabel(objectName="Eyebrow")
        self.title = QLabel(objectName="HeroTitle")
        self.title.setWordWrap(True)
        self.description = QLabel(objectName="HeroCopy")
        self.description.setWordWrap(True)
        layout.addWidget(self.eyebrow)
        layout.addWidget(self.title)
        layout.addWidget(self.description)
        self.scan_panel = DeviceScanPanel(self.catalog, self.language, self.settings)
        self.scan_panel.scan_completed.connect(self._on_scan_completed)
        layout.addWidget(self.scan_panel)
        self.copy_report_button = QPushButton()
        self.copy_report_button.setEnabled(False)
        self.copy_report_button.clicked.connect(self._copy_report)
        layout.addWidget(self.copy_report_button, 0)
        self.report_feedback = QLabel(objectName="Muted")
        self.report_feedback.setWordWrap(True)
        layout.addWidget(self.report_feedback)
        self.help_title = QLabel(objectName="CardTitle")
        layout.addWidget(self.help_title)
        self.help_items = []
        for index in range(1, 5):
            item = QLabel(objectName="CardCopy")
            item.setWordWrap(True)
            layout.addWidget(item)
            self.help_items.append(item)
        layout.addStretch(1)
        self.set_language(self.language)

    def set_language(self, language: str) -> None:
        self.language = language
        self.scan_panel.set_language(language)
        self.eyebrow.setText(self.t("feature.diagnostics.eyebrow"))
        self.title.setText(self.t("feature.diagnostics.title"))
        self.description.setText(self.t("feature.diagnostics.description"))
        self.copy_report_button.setText(self.t("diagnostics.copy_report"))
        self.report_feedback.setText(self.t(self.report_feedback_key))
        self.help_title.setText(self.t("diagnostics.help_title"))
        for index, item in enumerate(self.help_items, start=1):
            item.setText(self.t(f"diagnostics.help{index}"))

    def _on_scan_completed(self, result: object) -> None:
        diagnostic = result.get("diagnostic") if isinstance(result, dict) else None
        self.latest_diagnostic = diagnostic if isinstance(diagnostic, AdbDiagnostic) else None
        self.copy_report_button.setEnabled(self.latest_diagnostic is not None)
        self.report_feedback_key = "diagnostics.report_ready" if self.latest_diagnostic else "diagnostics.report_not_copied"
        self.report_feedback.setText(self.t(self.report_feedback_key))

    def _copy_report(self) -> None:
        if self.latest_diagnostic is None:
            return
        report = format_diagnostic_report(self.latest_diagnostic, self.t)
        QApplication.clipboard().setText(report)
        self.report_feedback_key = "diagnostics.report_copied"
        self.report_feedback.setText(self.t(self.report_feedback_key))
