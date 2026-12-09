"""APK inspection and explicitly confirmed ADB installation UI."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PySide6.QtCore import QProcess, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.device_detection import (
    identify_quest_model,
    parse_adb_devices,
    find_adb,
)
from pivac.modules.installation_assistant.apk import (
    ApkInspection,
    build_device_abi_query_arguments,
    build_install_arguments,
    compare_apk_abis,
    compare_sha256,
    inspect_apk,
    parse_device_abis,
)
from pivac.modules.toolbox.install_errors import classify_install_output


class InstallationPage(QWidget):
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
        self.apk_path: Path | None = None
        self.adb_path: Path | None = None
        self.stage = ""
        self.pending_serial = ""
        self.pending_device_abis: tuple[str, ...] = ()
        self.pending_model = ""
        self.action_status_key = "install.action_idle"
        self.action_status_values: dict[str, object] = {}
        self.hash_handle = None
        self.hash_object = hashlib.sha256()
        self.hash_path: Path | None = None
        self.hash_expected_signature: tuple[int, int] | None = None
        self.hash_bytes_read = 0
        self.hash_restarts = 0
        self.hash_digest = ""
        self.hash_status_key = "install.hash_waiting"
        self.hash_status_values: dict[str, object] = {}
        self.compare_status_key = "install.compare_waiting"
        self.process = QProcess(self)
        self.process.finished.connect(self._on_process_finished)
        self.process.errorOccurred.connect(self._on_process_error)
        self.process_timeout = QTimer(self)
        self.process_timeout.setSingleShot(True)
        self.process_timeout.timeout.connect(self._on_process_timeout)
        self.hash_timer = QTimer(self)
        self.hash_timer.setInterval(5)
        self.hash_timer.timeout.connect(self._hash_next_chunk)
        self._build()
        self.set_language(language)

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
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

        file_card = QFrame(objectName="Card")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(20, 18, 20, 18)
        file_layout.setSpacing(10)
        self.file_title = QLabel(objectName="CardTitle")
        self.file_status = QLabel(objectName="CardCopy")
        self.file_status.setWordWrap(True)
        file_layout.addWidget(self.file_title)
        file_layout.addWidget(self.file_status)
        row = QHBoxLayout()
        self.choose_button = QPushButton()
        self.choose_button.clicked.connect(self._choose_apk)
        row.addWidget(self.choose_button, 0)
        row.addStretch(1)
        file_layout.addLayout(row)
        layout.addWidget(file_card)

        verify_card = QFrame(objectName="Card")
        verify_layout = QVBoxLayout(verify_card)
        verify_layout.setContentsMargins(20, 18, 20, 18)
        verify_layout.setSpacing(10)
        self.verify_title = QLabel(objectName="CardTitle")
        self.verify_copy = QLabel(objectName="CardCopy")
        self.verify_copy.setWordWrap(True)
        self.hash_status = QLabel(objectName="Muted")
        self.hash_status.setWordWrap(True)
        self.hash_value = QLineEdit()
        self.hash_value.setReadOnly(True)
        self.hash_value.setPlaceholderText("SHA-256")
        hash_row = QHBoxLayout()
        hash_row.addWidget(self.hash_value, 1)
        self.copy_hash_button = QPushButton()
        self.copy_hash_button.clicked.connect(self._copy_hash)
        self.copy_hash_button.setEnabled(False)
        hash_row.addWidget(self.copy_hash_button)
        self.expected_hash = QLineEdit()
        self.expected_hash.textChanged.connect(self._clear_comparison)
        compare_row = QHBoxLayout()
        compare_row.addWidget(self.expected_hash, 1)
        self.compare_hash_button = QPushButton()
        self.compare_hash_button.clicked.connect(self._compare_hash)
        self.compare_hash_button.setEnabled(False)
        compare_row.addWidget(self.compare_hash_button)
        self.compare_status = QLabel(objectName="Muted")
        self.compare_status.setWordWrap(True)
        self.hash_caveat = QLabel(objectName="Muted")
        self.hash_caveat.setWordWrap(True)
        verify_layout.addWidget(self.verify_title)
        verify_layout.addWidget(self.verify_copy)
        verify_layout.addWidget(self.hash_status)
        verify_layout.addLayout(hash_row)
        verify_layout.addLayout(compare_row)
        verify_layout.addWidget(self.compare_status)
        verify_layout.addWidget(self.hash_caveat)
        layout.addWidget(verify_card)

        install_card = QFrame(objectName="HeroCard")
        install_layout = QVBoxLayout(install_card)
        install_layout.setContentsMargins(20, 18, 20, 18)
        install_layout.setSpacing(10)
        self.safety_copy = QLabel(objectName="CardCopy")
        self.safety_copy.setWordWrap(True)
        install_layout.addWidget(self.safety_copy)
        self.action_status = QLabel(objectName="Muted")
        self.action_status.setWordWrap(True)
        install_layout.addWidget(self.action_status)
        self.install_button = QPushButton(objectName="PrimaryButton")
        self.install_button.clicked.connect(self._check_device)
        self.install_button.setEnabled(False)
        install_layout.addWidget(self.install_button, 0)
        layout.addWidget(install_card)
        layout.addStretch(1)

    def set_language(self, language: str) -> None:
        self.language = language
        self.eyebrow.setText(self.t("feature.install.eyebrow"))
        self.title.setText(self.t("feature.install.title"))
        self.description.setText(self.t("feature.install.description"))
        self.file_title.setText(self.t("install.file_title"))
        self.choose_button.setText(self.t("install.choose_apk"))
        self.safety_copy.setText(self.t("install.safety_copy"))
        self.install_button.setText(self.t("install.install_button"))
        self.verify_title.setText(self.t("install.verify_title"))
        self.verify_copy.setText(self.t("install.verify_copy"))
        self.copy_hash_button.setText(self.t("install.copy_hash"))
        self.expected_hash.setPlaceholderText(self.t("install.expected_hash_placeholder"))
        self.compare_hash_button.setText(self.t("install.compare_hash"))
        self.hash_caveat.setText(self.t("install.hash_caveat"))
        self.hash_status.setText(self.t(self.hash_status_key, **self.hash_status_values))
        self.compare_status.setText(self.t(self.compare_status_key))
        self.action_status.setText(
            self.t(self.action_status_key, **self.action_status_values)
        )
        if self.apk_path is None:
            self.file_status.setText(self.t("install.no_file"))
        else:
            inspection = inspect_apk(self.apk_path)
            self.file_status.setText(
                self._format_preflight(inspection)
                if inspection.valid
                else self.t("install.file_invalid")
            )

    def _format_preflight(self, inspection: ApkInspection) -> str:
        lines = [
            self.t(
                "install.file_ready",
                name=self.apk_path.name if self.apk_path else "",
                size_mb=f"{inspection.size_bytes / (1024 * 1024):.1f}",
            ),
            self.t("install.preflight_entries", count=inspection.entry_count),
            self.t("install.preflight_dex", count=inspection.dex_count),
        ]
        if inspection.native_abis:
            lines.append(
                self.t("install.preflight_abis", abis=", ".join(inspection.native_abis))
            )
        else:
            lines.append(self.t("install.preflight_no_abis"))
        lines.append(self.t("install.preflight_caveat"))
        return "\n".join(lines)

    def _choose_apk(self) -> None:
        file_name, _selected_filter = QFileDialog.getOpenFileName(
            self,
            self.t("install.dialog_title"),
            "",
            "Android package (*.apk)",
        )
        if not file_name:
            return
        path = Path(file_name)
        inspection = inspect_apk(path)
        if not inspection.valid:
            self._stop_hashing()
            self.apk_path = None
            self.hash_value.clear()
            self.hash_digest = ""
            self.copy_hash_button.setEnabled(False)
            self.compare_hash_button.setEnabled(False)
            self.expected_hash.clear()
            self.file_status.setText(self.t(f"install.invalid.{inspection.reason}"))
            self.install_button.setEnabled(False)
            self._set_hash_status("install.hash_waiting")
            return
        self.apk_path = path.resolve()
        self._start_hashing(self.apk_path)
        self.file_status.setText(self._format_preflight(inspection))
        self._set_action_status("install.ready_to_check")
        self.install_button.setEnabled(True)

    def _start_hashing(self, path: Path, clear_expected: bool = True) -> None:
        self._stop_hashing()
        if clear_expected:
            self.hash_restarts = 0
        self.hash_path = path
        self.hash_object = hashlib.sha256()
        self.hash_bytes_read = 0
        self.hash_digest = ""
        self.hash_value.clear()
        if clear_expected:
            self.expected_hash.clear()
        self.copy_hash_button.setEnabled(False)
        self.compare_hash_button.setEnabled(False)
        self.compare_status_key = "install.compare_waiting"
        self.compare_status.setText(self.t(self.compare_status_key))
        try:
            stat = path.stat()
            self.hash_expected_signature = (stat.st_size, stat.st_mtime_ns)
            self.hash_handle = path.open("rb")
        except OSError:
            self.hash_expected_signature = None
            self.hash_handle = None
            self._set_hash_status("install.hash_error")
            return
        self._set_hash_status("install.hash_progress", done_mb="0.0", total_mb=f"{stat.st_size / 1048576:.1f}")
        self.hash_timer.start()

    def _stop_hashing(self) -> None:
        self.hash_timer.stop()
        if self.hash_handle is not None:
            try:
                self.hash_handle.close()
            except OSError:
                pass
        self.hash_handle = None

    def _hash_next_chunk(self) -> None:
        if self.hash_handle is None or self.hash_path is None:
            self.hash_timer.stop()
            return
        try:
            chunk = self.hash_handle.read(1024 * 1024)
        except OSError:
            self._stop_hashing()
            self._set_hash_status("install.hash_error")
            return
        if chunk:
            self.hash_object.update(chunk)
            self.hash_bytes_read += len(chunk)
            total_mb = (self.hash_expected_signature[0] / 1048576) if self.hash_expected_signature else 0
            self._set_hash_status(
                "install.hash_progress",
                done_mb=f"{self.hash_bytes_read / 1048576:.1f}",
                total_mb=f"{total_mb:.1f}",
            )
            return
        self._stop_hashing()
        if not self._hash_file_is_unchanged():
            if self.hash_restarts < 2:
                self.hash_restarts += 1
                self._start_hashing(self.hash_path, clear_expected=False)
            else:
                self.hash_expected_signature = None
                self.hash_restarts = 0
                self._set_hash_status("install.hash_unstable")
            return
        self.hash_restarts = 0
        self.hash_digest = self.hash_object.hexdigest()
        self.hash_value.setText(self.hash_digest)
        self.copy_hash_button.setEnabled(True)
        self.compare_hash_button.setEnabled(True)
        self._set_hash_status("install.hash_ready")

    def _hash_file_is_unchanged(self) -> bool:
        if self.hash_path is None or self.hash_expected_signature is None:
            return False
        try:
            stat = self.hash_path.stat()
        except OSError:
            return False
        return (stat.st_size, stat.st_mtime_ns) == self.hash_expected_signature

    def _copy_hash(self) -> None:
        if not self.hash_digest:
            return
        if not self._hash_file_is_unchanged():
            if self.hash_path:
                self._start_hashing(self.hash_path, clear_expected=False)
            self._set_hash_status("install.hash_changed")
            return
        QApplication.clipboard().setText(self.hash_digest)
        self._set_hash_status("install.hash_copied")

    def _compare_hash(self) -> None:
        if not self.hash_digest:
            return
        if not self._hash_file_is_unchanged():
            if self.hash_path:
                self._start_hashing(self.hash_path, clear_expected=False)
            self._set_hash_status("install.hash_changed")
            self.compare_status_key = "install.compare_waiting"
            self.compare_status.setText(self.t(self.compare_status_key))
            return
        result = compare_sha256(self.expected_hash.text(), self.hash_digest)
        self.compare_status_key = f"install.compare_{result}"
        self.compare_status.setText(self.t(self.compare_status_key))

    def _clear_comparison(self, _text: str = "") -> None:
        self.compare_status_key = "install.compare_waiting"
        self.compare_status.setText(self.t(self.compare_status_key))

    def _set_hash_status(self, key: str, **values: object) -> None:
        self.hash_status_key = key
        self.hash_status_values = values
        self.hash_status.setText(self.t(key, **values))

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        self._stop_hashing()
        super().closeEvent(event)

    def _check_device(self) -> None:
        if self.apk_path is None or self.process.state() != QProcess.ProcessState.NotRunning:
            return
        inspection = inspect_apk(self.apk_path)
        if not inspection.valid:
            self.apk_path = None
            self.file_status.setText(self.t("install.file_invalid"))
            self.install_button.setEnabled(False)
            return
        configured = self.settings.load().get("adb_path")
        self.adb_path = find_adb(configured if isinstance(configured, str) else None)
        if self.adb_path is None:
            self._set_action_status("install.adb_missing")
            return
        self.stage = "scan"
        self.install_button.setEnabled(False)
        self._set_action_status("install.checking_device")
        self.process_timeout.start(10_000)
        self.process.start(str(self.adb_path), ["devices", "-l"])

    def _on_process_finished(self, exit_code: int, _exit_status: QProcess.ExitStatus) -> None:
        self.process_timeout.stop()
        if self.stage == "scan":
            self.stage = ""
            if exit_code != 0:
                self._set_action_status("install.connection_error")
                self.install_button.setEnabled(self.apk_path is not None)
                return
            output = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
            devices = parse_adb_devices(output)
            supported = [
                device for device in devices
                if device.state == "device" and identify_quest_model(device.model)
            ]
            if len(supported) != 1:
                key = "install.quest_not_found" if not supported else "install.multiple_quests"
                self._set_action_status(key)
                self.install_button.setEnabled(self.apk_path is not None)
                return
            self.pending_serial = supported[0].serial
            model_id = identify_quest_model(supported[0].model)
            model = self.t(f"device.{model_id}")
            self.pending_model = model
            try:
                arguments = build_device_abi_query_arguments(self.pending_serial)
            except ValueError:
                self._set_action_status("install.connection_error")
                self.install_button.setEnabled(self.apk_path is not None)
                return
            self.stage = "device_abis"
            self._set_action_status("install.checking_abi")
            self.process_timeout.start(10_000)
            self.process.start(str(self.adb_path), arguments)
            return
        if self.stage == "device_abis":
            self.stage = ""
            output = (
                bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
                if exit_code == 0
                else ""
            )
            self.pending_device_abis = parse_device_abis(output)
            if not self.pending_device_abis:
                self._set_action_status("install.abi_check_unavailable")
            self._confirm_install(self.pending_model)
            return
        if self.stage == "install":
            self.stage = ""
            stdout = bytes(self.process.readAllStandardOutput()).decode("utf-8", errors="replace")
            stderr = bytes(self.process.readAllStandardError()).decode("utf-8", errors="replace")
            outcome = classify_install_output(f"{stdout}\n{stderr}")
            self._set_action_status(outcome.message_key)
            self.install_button.setEnabled(self.apk_path is not None)

    def _confirm_install(self, model: str) -> None:
        if self.apk_path is None:
            self.install_button.setEnabled(False)
            return
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(self.t("install.confirm_title"))
        inspection = inspect_apk(self.apk_path)
        compatibility = self._smart_match_message(inspection)
        dialog.setText(
            self.t(
                "install.confirm_body",
                name=self.apk_path.name,
                model=model,
                compatibility=compatibility,
            )
        )
        dialog.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        dialog.setButtonText(QMessageBox.StandardButton.Yes, self.t("common.yes"))
        dialog.setButtonText(QMessageBox.StandardButton.No, self.t("common.no"))
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            self._set_action_status("install.cancelled")
            self.install_button.setEnabled(True)
            return
        # Re-check the file after the consent dialog, then run only this
        # explicit install command against the exact authorized Quest serial.
        inspection = inspect_apk(self.apk_path)
        if not inspection.valid:
            self._set_action_status("install.file_invalid")
            self.install_button.setEnabled(False)
            return
        self.stage = "install"
        self._set_action_status("install.installing")
        self.process_timeout.start(300_000)
        self.process.start(
            str(self.adb_path),
            build_install_arguments(self.pending_serial, self.apk_path),
        )

    def _smart_match_message(self, inspection: ApkInspection) -> str:
        comparison = compare_apk_abis(inspection.native_abis, self.pending_device_abis)
        if comparison.status == "match":
            return self.t(
                "install.smart_match_match", abis=", ".join(comparison.matching_abis)
            )
        if comparison.status == "mismatch":
            return self.t(
                "install.smart_match_mismatch",
                apk_abis=", ".join(inspection.native_abis),
                device_abis=", ".join(self.pending_device_abis),
            )
        if comparison.status == "no_native_code":
            return self.t("install.smart_match_no_native")
        return self.t("install.smart_match_unknown")

    def _on_process_timeout(self) -> None:
        stage = self.stage
        self.stage = ""
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
        if stage == "device_abis":
            self.pending_device_abis = ()
            self._set_action_status("install.abi_check_unavailable")
            self._confirm_install(self.pending_model)
            return
        self._set_action_status("connection.timeout")
        self.install_button.setEnabled(self.apk_path is not None)

    def _on_process_error(self, _error: QProcess.ProcessError) -> None:
        self.process_timeout.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        stage = self.stage
        self.stage = ""
        if stage == "device_abis":
            self.pending_device_abis = ()
            self._set_action_status("install.abi_check_unavailable")
            self._confirm_install(self.pending_model)
            return
        key = (
            classify_install_output("ADB install process failed").message_key
            if stage == "install"
            else "install.connection_error"
        )
        self._set_action_status(key)
        self.install_button.setEnabled(self.apk_path is not None)

    def _set_action_status(self, key: str, **values: object) -> None:
        self.action_status_key = key
        self.action_status_values = values
        self.action_status.setText(self.t(key, **values))
