"""Opt-in ADB scan and read-only Quest health checks."""

from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import QProcess, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.device_detection import (
    DeviceScanResult,
    DeviceScanStatus,
    find_adb,
    identify_quest_model,
)
from pivac.modules.troubleshooting.diagnostics import (
    AdbDiagnostic,
    QuestHealth,
    build_health_check_arguments,
    make_diagnostic,
    parse_android_version,
    parse_battery_level,
    parse_data_available_bytes,
)


class DeviceScanPanel(QFrame):
    """Runs ADB checks only after a click; Quest health reads are non-mutating."""

    HEALTH_STAGES = ("battery", "storage", "android")

    scan_completed = Signal(object)

    def __init__(
        self,
        catalog: TranslationCatalog,
        language: str,
        settings: SettingsStore,
    ) -> None:
        super().__init__(objectName="Card")
        self.catalog = catalog
        self.language = language
        self.settings = settings
        self.adb_path = None
        self.stage = ""
        self.version_output = ""
        self.diagnostic: AdbDiagnostic | None = None
        self.target_serial = ""
        self.health_values: dict[str, object] = {}
        self.health_partial = False
        self.status_key = "connection.press_scan"
        self.status_values: dict[str, object] = {}
        self.details_key: str | None = None
        self.details_values: dict[str, object] = {}
        self._build()
        self.process = QProcess(self)
        self.process.finished.connect(self._on_process_finished)
        self.process.errorOccurred.connect(self._on_process_error)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.setInterval(8000)
        self.timeout.timeout.connect(self._on_timeout)
        self._render()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(19, 17, 19, 17)
        layout.setSpacing(11)
        self.title = QLabel(objectName="CardTitle")
        self.status = QLabel(objectName="CardCopy")
        self.status.setWordWrap(True)
        self.details = QLabel(objectName="Muted")
        self.details.setWordWrap(True)
        self.scan_button = QPushButton(objectName="PrimaryButton")
        self.scan_button.clicked.connect(self.run_scan)
        layout.addWidget(self.title)
        layout.addWidget(self.status)
        layout.addWidget(self.details)
        row = QHBoxLayout()
        row.addWidget(self.scan_button, 0)
        row.addStretch(1)
        layout.addLayout(row)

    def set_language(self, language: str) -> None:
        self.language = language
        self._render()

    def run_scan(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        saved_path = self.settings.load().get("adb_path")
        self.adb_path = find_adb(saved_path if isinstance(saved_path, str) else None)
        self.version_output = ""
        self.diagnostic = None
        self.target_serial = ""
        self.health_values = {
            "battery_percent": None,
            "storage_available_bytes": None,
            "android_version": "",
        }
        self.health_partial = False
        if self.adb_path is None:
            self._set_status("connection.adb_missing")
            self.details_key = None
            self.details_values = {}
            self.details.clear()
            self._set_running(False)
            self.scan_completed.emit({"diagnostic": None, "adb_path": None})
            return
        self.stage = "version"
        self._set_running(True)
        self._set_status("connection.checking")
        self._set_details("connection.adb_path", path=str(self.adb_path))
        self.timeout.start()
        self.process.start(str(self.adb_path), ["version"])

    def _on_process_finished(self, exit_code: int, _exit_status: QProcess.ExitStatus) -> None:
        self.timeout.stop()
        if self.stage == "version":
            self.version_output = bytes(self.process.readAllStandardOutput()).decode(
                "utf-8", errors="replace"
            ) if exit_code == 0 else ""
            self.stage = "devices"
            self.timeout.start()
            self.process.start(str(self.adb_path), ["devices", "-l"])
            return
        if self.stage != "devices":
            if self.stage in self.HEALTH_STAGES:
                output = (
                    bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
                    if exit_code == 0
                    else ""
                )
                self._accept_health_output(self.stage, output)
                self._start_next_health_stage()
            return
        if exit_code != 0:
            self.stage = ""
            self._set_status("connection.scan_error")
            self._set_details("connection.adb_path", path=str(self.adb_path))
            self._set_running(False)
            self.scan_completed.emit({"diagnostic": None, "adb_path": self.adb_path})
            return
        output = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
        self.diagnostic = make_diagnostic(self.version_output, output)
        supported = [
            device
            for device in self.diagnostic.devices
            if device.state == "device" and identify_quest_model(device.model)
        ]
        if self.diagnostic.scan.status == DeviceScanStatus.SUPPORTED and len(supported) == 1:
            self.target_serial = supported[0].serial
            self.stage = self.HEALTH_STAGES[0]
            self._start_health_stage()
            return
        self._finish_scan()

    def _start_health_stage(self) -> None:
        if not self.target_serial or self.adb_path is None:
            self._finish_scan()
            return
        try:
            arguments = build_health_check_arguments(self.target_serial, self.stage)
        except ValueError:
            self.health_partial = True
            self._finish_scan()
            return
        self._set_status("connection.reading_health")
        self.timeout.start()
        self.process.start(str(self.adb_path), arguments)

    def _accept_health_output(self, stage: str, output: str) -> None:
        parsers = {
            "battery": ("battery_percent", parse_battery_level),
            "storage": ("storage_available_bytes", parse_data_available_bytes),
            "android": ("android_version", parse_android_version),
        }
        key, parser = parsers[stage]
        self.health_values[key] = parser(output)
        if self.health_values[key] in (None, ""):
            self.health_partial = True

    def _start_next_health_stage(self) -> None:
        try:
            next_index = self.HEALTH_STAGES.index(self.stage) + 1
        except ValueError:
            self._finish_scan()
            return
        if next_index >= len(self.HEALTH_STAGES):
            self._finish_scan()
            return
        self.stage = self.HEALTH_STAGES[next_index]
        self._start_health_stage()

    def _finish_scan(self) -> None:
        self.timeout.stop()
        self.stage = ""
        if self.diagnostic is not None and self.target_serial:
            self.diagnostic = replace(
                self.diagnostic,
                health=QuestHealth(**self.health_values),
            )
        self._render_result(self.diagnostic) if self.diagnostic else None
        self._set_running(False)
        self.scan_completed.emit({"diagnostic": self.diagnostic, "adb_path": self.adb_path})

    def _on_process_error(self, _error: QProcess.ProcessError) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self.timeout.stop()
        if self.stage in self.HEALTH_STAGES:
            self._accept_health_output(self.stage, "")
            self._start_next_health_stage()
            return
        self.stage = ""
        self._set_status("connection.scan_error")
        self._set_details("connection.retry_hint")
        self._set_running(False)
        self.scan_completed.emit({"diagnostic": None, "adb_path": self.adb_path})

    def _on_timeout(self) -> None:
        timed_out_stage = self.stage
        if timed_out_stage in self.HEALTH_STAGES and self.diagnostic is not None:
            self.health_partial = True
            self.stage = ""
            if self.process.state() != QProcess.ProcessState.NotRunning:
                self.process.kill()
            self._finish_scan()
            return
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
        self.stage = ""
        self._set_status("connection.scan_error")
        self._set_details("connection.timeout")
        self._set_running(False)
        self.scan_completed.emit({"diagnostic": None, "adb_path": self.adb_path})

    def _render_result(self, diagnostic: AdbDiagnostic) -> None:
        status_keys = {
            DeviceScanStatus.SUPPORTED: "connection.quest_found",
            DeviceScanStatus.NO_DEVICE: "connection.no_device",
            DeviceScanStatus.UNAUTHORIZED: "connection.unauthorized",
            DeviceScanStatus.OFFLINE: "connection.offline",
            DeviceScanStatus.UNSUPPORTED: "connection.unsupported",
        }
        supported_count = sum(
            device.state == "device" and bool(identify_quest_model(device.model))
            for device in diagnostic.devices
        )
        if diagnostic.scan.status == DeviceScanStatus.SUPPORTED and supported_count > 1:
            self._set_status("ready.state_multiple")
        elif diagnostic.scan.status == DeviceScanStatus.SUPPORTED:
            model_name = self.t(f"device.{diagnostic.scan.model_id}")
            self._set_status(status_keys[diagnostic.scan.status], model=model_name)
        else:
            self._set_status(status_keys[diagnostic.scan.status])
        version = diagnostic.version or self.t("connection.adb_version_unknown")
        self.details_key = None
        self.details_values = {}
        details = [
            version,
            self.t("connection.devices_seen", count=len(diagnostic.devices)),
        ]
        if diagnostic.health is not None:
            health = diagnostic.health
            battery = (
                self.t("diagnostics.value_percent", value=health.battery_percent)
                if health.battery_percent is not None
                else self.t("diagnostics.value_unavailable")
            )
            storage = (
                self.t(
                    "diagnostics.value_gigabytes",
                    value=f"{health.storage_available_bytes / (1024 ** 3):.1f}",
                )
                if health.storage_available_bytes is not None
                else self.t("diagnostics.value_unavailable")
            )
            android = health.android_version or self.t("diagnostics.value_unavailable")
            details.extend(
                (
                    self.t("connection.health_battery", value=battery),
                    self.t("connection.health_storage", value=storage),
                    self.t("connection.health_android", version=android),
                )
            )
            if self.health_partial:
                details.append(self.t("connection.health_partial"))
        self.details.setText("\n".join(details))

    def _set_running(self, running: bool) -> None:
        self.scan_button.setEnabled(not running)
        self.scan_button.setText(self.t("connection.scanning" if running else "connection.scan"))

    def _render(self) -> None:
        self.title.setText(self.t("connection.scan_title"))
        self._set_running(self.process.state() != QProcess.ProcessState.NotRunning if hasattr(self, "process") else False)
        if self.diagnostic is not None:
            self._render_result(self.diagnostic)
        else:
            self.status.setText(self.t(self.status_key, **self.status_values))
            if self.details_key:
                self.details.setText(self.t(self.details_key, **self.details_values))

    def _set_status(self, key: str, **values: object) -> None:
        self.status_key = key
        self.status_values = values
        self.status.setText(self.t(key, **values))

    def _set_details(self, key: str, **values: object) -> None:
        self.details_key = key
        self.details_values = values
        self.details.setText(self.t(key, **values))
        if self.diagnostic is not None:
            self._render_result(self.diagnostic)
