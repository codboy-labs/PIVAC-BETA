"""Purple startup screen with opt-in, read-only USB headset detection."""

from __future__ import annotations

from pathlib import Path
import os

from PySide6.QtCore import QProcess, QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.device_detection import (
    DeviceScanStatus,
    classify_adb_devices,
    find_adb,
    is_valid_adb_executable,
)


class WelcomePage(QWidget):
    language_requested = Signal(str)
    headset_detected = Signal(str)
    developer_access_requested = Signal()

    def __init__(
        self,
        catalog: TranslationCatalog,
        language: str,
        settings: SettingsStore,
    ) -> None:
        super().__init__(objectName="WelcomeScreen")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.catalog = catalog
        self.language = language
        self.settings = settings
        self.scanning = False
        self.status_key = "welcome.status_idle"
        self.model_id: str | None = None
        self.process = QProcess(self)
        self.process.finished.connect(self._on_process_finished)
        self.process.errorOccurred.connect(self._on_process_error)
        self.scan_timer = QTimer(self)
        self.scan_timer.setInterval(2500)
        self.scan_timer.timeout.connect(self._scan_once)
        self.timeout_timer = QTimer(self)
        self.timeout_timer.setSingleShot(True)
        self.timeout_timer.setInterval(7000)
        self.timeout_timer.timeout.connect(self._on_process_timeout)
        self._build()
        self._render_language()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(44, 26, 44, 26)
        layout.setSpacing(12)

        top = QHBoxLayout()
        self.brand = QLabel("PIVAC BETA", objectName="WelcomeBrand")
        self.brand.setObjectName("WelcomeBrand")
        top.addWidget(self.brand)
        top.addStretch(1)
        self.language_label = QLabel()
        self.language_label.setObjectName("WelcomeHint")
        top.addWidget(self.language_label)
        self.language_buttons: dict[str, QPushButton] = {}
        for language, text in (("ru", "RU"), ("en", "EN")):
            button = QPushButton(text)
            button.setObjectName("WelcomeLanguageButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, selected=language: self.language_requested.emit(selected))
            self.language_buttons[language] = button
            top.addWidget(button)
        layout.addLayout(top)
        layout.addStretch(2)

        self.title = QLabel()
        self.title.setObjectName("WelcomeTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.title)
        layout.addSpacing(38)
        self.instruction = QLabel()
        self.instruction.setObjectName("WelcomeInstruction")
        self.instruction.setWordWrap(True)
        self.instruction.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.instruction)
        self.usb_note = QLabel()
        self.usb_note.setObjectName("WelcomeHint")
        self.usb_note.setWordWrap(True)
        self.usb_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.usb_note)
        layout.addSpacing(18)

        actions = QHBoxLayout()
        actions.addStretch(1)
        self.scan_button = QPushButton()
        self.scan_button.setObjectName("WelcomePrimaryButton")
        self.scan_button.setMinimumWidth(210)
        self.scan_button.clicked.connect(self._toggle_scan)
        actions.addWidget(self.scan_button)
        self.adb_button = QPushButton()
        self.adb_button.setObjectName("WelcomeSecondaryButton")
        self.adb_button.clicked.connect(self._choose_adb)
        actions.addWidget(self.adb_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.status = QLabel()
        self.status.setObjectName("WelcomeStatus")
        self.status.setWordWrap(True)
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
        layout.addStretch(2)
        self.feedback = QLabel()
        self.feedback.setObjectName("WelcomeFeedback")
        self.feedback.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.feedback)
        corner_actions = QHBoxLayout()
        corner_actions.addStretch(1)
        self.developer_access_button = QPushButton(objectName="WelcomeDeveloperButton")
        self.developer_access_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.developer_access_button.clicked.connect(self.developer_access_requested.emit)
        corner_actions.addWidget(self.developer_access_button)
        layout.addLayout(corner_actions)

    def set_language(self, language: str) -> None:
        self.language = language
        self._render_language()

    def _render_language(self) -> None:
        self.title.setText(self.t("welcome.title"))
        self.instruction.setText(self.t("welcome.connect"))
        self.usb_note.setText(self.t("welcome.usb_note"))
        self.language_label.setText(self.t("language.label"))
        for language, button in self.language_buttons.items():
            button.setChecked(language == self.language)
        self.scan_button.setText(self.t("welcome.stop_scan" if self.scanning else "welcome.start_scan"))
        self.adb_button.setText(self.t("welcome.choose_adb"))
        self.feedback.setText(self.t("welcome.feedback"))
        self.developer_access_button.setText(self.t("welcome.developer_access"))
        self.adb_button.setEnabled(not self.scanning)
        values = {"model": self.t(f"device.{self.model_id}")} if self.model_id else {}
        self.status.setText(self.t(self.status_key, **values))

    def _toggle_scan(self) -> None:
        if self.scanning:
            self._stop_scan()
            self.status_key = "welcome.status_stopped"
            self._render_language()
            return

        configured_path = self.settings.load().get("adb_path")
        self.adb_path = find_adb(configured_path if isinstance(configured_path, str) else None)
        if self.adb_path is None:
            self.status_key = "welcome.status_missing_adb"
            self._render_language()
            return

        self.scanning = True
        self.model_id = None
        self.status_key = "welcome.status_searching"
        self._render_language()
        self._scan_once()
        self.scan_timer.start()

    def _stop_scan(self) -> None:
        self.scanning = False
        self.scan_timer.stop()
        self.timeout_timer.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

    def _scan_once(self) -> None:
        if not self.scanning or self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self.process.start(str(self.adb_path), ["devices", "-l"])
        self.timeout_timer.start()

    def _on_process_finished(self, exit_code: int, _exit_status: QProcess.ExitStatus) -> None:
        self.timeout_timer.stop()
        if not self.scanning:
            return
        if exit_code != 0:
            self.status_key = "welcome.status_adb_error"
            self._render_language()
            return
        output = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        result = classify_adb_devices(output)
        if result.status == DeviceScanStatus.SUPPORTED and result.model_id:
            self._stop_scan()
            self.model_id = result.model_id
            self.status_key = "welcome.status_detected"
            self._render_language()
            self.headset_detected.emit(result.model_id)
            return

        status_keys = {
            DeviceScanStatus.NO_DEVICE: "welcome.status_no_device",
            DeviceScanStatus.UNAUTHORIZED: "welcome.status_unauthorized",
            DeviceScanStatus.OFFLINE: "welcome.status_offline",
            DeviceScanStatus.UNSUPPORTED: "welcome.status_unsupported",
        }
        self.status_key = status_keys[result.status]
        self._render_language()

    def _on_process_error(self, _error: QProcess.ProcessError) -> None:
        self.timeout_timer.stop()
        if self.scanning and self.process.state() == QProcess.ProcessState.NotRunning:
            self.scanning = False
            self.scan_timer.stop()
            self.status_key = "welcome.status_adb_error"
            self._render_language()

    def _on_process_timeout(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
            if self.scanning:
                self.status_key = "welcome.status_adb_error"
                self._render_language()

    def _choose_adb(self) -> None:
        file_filter = (
            "ADB executable (adb.exe)"
            if os.name == "nt"
            else "ADB executable (adb adb.exe);;All files (*)"
        )
        file_name, _selected_filter = QFileDialog.getOpenFileName(
            self,
            self.t("welcome.adb_dialog_title"),
            "",
            file_filter,
        )
        if not file_name:
            return
        path = Path(file_name)
        if not is_valid_adb_executable(path):
            self.status_key = "welcome.status_invalid_adb"
            self._render_language()
            return
        try:
            self.settings.save_adb_path(str(path.resolve()))
        except OSError:
            QMessageBox.warning(
                self,
                self.t("settings.error_title"),
                self.t("settings.error_body"),
            )
            return
        self.status_key = "welcome.status_adb_saved"
        self._render_language()
