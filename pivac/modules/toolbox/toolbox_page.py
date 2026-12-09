"""Confirmed Quest utilities contributed for PIVAC Toolbox."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QProcess, QTimer
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.modules.connection_manager.device_detection import (
    find_adb,
    identify_quest_model,
    parse_adb_devices,
)
from pivac.modules.toolbox import apps, device_info, install_errors, obb, screenshot, wireless


INFO_ORDER = ("battery", "meminfo", "storage", "firmware", "sdk")


class ToolboxPage(QWidget):
    """Extra ADB actions. Every headset change has a specific confirmation."""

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
        self.adb_path: Path | None = None
        self.serial = ""
        self.model = ""
        self.stage = ""
        self.status_key = "toolbox.status.idle"
        self.status_values: dict[str, object] = {}
        self.stdout = bytearray()
        self.stderr = bytearray()
        self.pending_package = ""
        self.approved_serial = ""
        self.apps_loaded = False
        self.selected_obb: Path | None = None
        self.obb_package = ""
        self.obb_version = 0
        self.wifi_ip = ""
        self.info_index = 0
        self.info_values: dict[str, object] = {}

        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self._read_stdout)
        self.process.readyReadStandardError.connect(self._read_stderr)
        self.process.finished.connect(self._on_process_finished)
        self.process.errorOccurred.connect(self._on_process_error)
        self.timeout_timer = QTimer(self)
        self.timeout_timer.setSingleShot(True)
        self.timeout_timer.timeout.connect(self._on_process_timeout)
        self._build()
        self.set_language(language)

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 20)
        layout.setSpacing(14)

        self.eyebrow = QLabel(objectName="Eyebrow")
        self.title = QLabel(objectName="HeroTitle")
        self.title.setWordWrap(True)
        self.description = QLabel(objectName="HeroCopy")
        self.description.setWordWrap(True)
        layout.addWidget(self.eyebrow)
        layout.addWidget(self.title)
        layout.addWidget(self.description)

        self.status = QLabel(objectName="Muted")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        apps_card, apps_layout, self.apps_heading, self.apps_description = self._card(
            "toolbox.card_apps.title", "toolbox.card_apps.description"
        )
        self.apps_list = QListWidget()
        self.apps_list.setMinimumHeight(110)
        self.apps_list.setMaximumHeight(210)
        self.apps_list.itemSelectionChanged.connect(self._sync_buttons)
        self.apps_empty = QLabel(objectName="Muted")
        apps_buttons = QHBoxLayout()
        self.apps_refresh_button = QPushButton()
        self.apps_refresh_button.clicked.connect(lambda: self._begin("apps_list"))
        self.apps_uninstall_button = QPushButton()
        self.apps_uninstall_button.clicked.connect(self._uninstall_selected)
        apps_buttons.addWidget(self.apps_refresh_button)
        apps_buttons.addWidget(self.apps_uninstall_button)
        apps_buttons.addStretch(1)
        apps_layout.addWidget(self.apps_list)
        apps_layout.addWidget(self.apps_empty)
        apps_layout.addLayout(apps_buttons)
        layout.addWidget(apps_card)

        wireless_card, wireless_layout, self.wireless_heading, self.wireless_description = self._card(
            "toolbox.card_wireless.title", "toolbox.card_wireless.description"
        )
        self.wireless_ip_label = QLabel()
        self.wireless_ip_edit = QLineEdit()
        self.wireless_ip_edit.setPlaceholderText(self.t("toolbox.wireless.ip_placeholder"))
        self.wireless_ip_edit.textChanged.connect(self._sync_buttons)
        ip_row = QHBoxLayout()
        ip_row.addWidget(self.wireless_ip_label)
        ip_row.addWidget(self.wireless_ip_edit, 1)
        self.wireless_enable_button = QPushButton()
        self.wireless_enable_button.setObjectName("PrimaryButton")
        self.wireless_enable_button.clicked.connect(lambda: self._begin("wireless_enable"))
        self.wireless_connect_button = QPushButton()
        self.wireless_connect_button.clicked.connect(self._connect_wireless)
        self.wireless_disconnect_button = QPushButton()
        self.wireless_disconnect_button.clicked.connect(self._disconnect_wireless)
        wireless_layout.addLayout(ip_row)
        wireless_buttons = QHBoxLayout()
        wireless_buttons.addWidget(self.wireless_enable_button)
        wireless_buttons.addWidget(self.wireless_connect_button)
        wireless_buttons.addWidget(self.wireless_disconnect_button)
        wireless_buttons.addStretch(1)
        wireless_layout.addLayout(wireless_buttons)
        layout.addWidget(wireless_card)

        obb_card, obb_layout, self.obb_heading, self.obb_description = self._card(
            "toolbox.card_obb.title", "toolbox.card_obb.description"
        )
        self.obb_file_status = QLabel()
        self.obb_file_status.setWordWrap(True)
        obb_buttons = QHBoxLayout()
        self.obb_choose_button = QPushButton()
        self.obb_choose_button.clicked.connect(self._choose_obb)
        self.obb_copy_button = QPushButton()
        self.obb_copy_button.setObjectName("PrimaryButton")
        self.obb_copy_button.clicked.connect(self._copy_obb)
        obb_buttons.addWidget(self.obb_choose_button)
        obb_buttons.addWidget(self.obb_copy_button)
        obb_buttons.addStretch(1)
        obb_layout.addWidget(self.obb_file_status)
        obb_layout.addLayout(obb_buttons)
        layout.addWidget(obb_card)

        screenshot_card, screenshot_layout, self.screenshot_heading, self.screenshot_description = self._card(
            "toolbox.card_screenshot.title", "toolbox.card_screenshot.description"
        )
        self.screenshot_button = QPushButton()
        self.screenshot_button.clicked.connect(self._take_screenshot)
        screenshot_layout.addWidget(self.screenshot_button, 0)
        layout.addWidget(screenshot_card)

        info_card, info_layout, self.info_heading, self.info_description = self._card(
            "toolbox.card_info.title", "toolbox.info.waiting"
        )
        self.info_button = QPushButton()
        self.info_button.clicked.connect(lambda: self._begin("device_info"))
        self.info_result = QLabel()
        self.info_result.setWordWrap(True)
        info_layout.addWidget(self.info_button, 0)
        info_layout.addWidget(self.info_result)
        layout.addWidget(info_card)

        layout.addStretch(1)
        self.action_buttons = [
            self.apps_refresh_button,
            self.apps_uninstall_button,
            self.wireless_enable_button,
            self.wireless_connect_button,
            self.wireless_disconnect_button,
            self.obb_choose_button,
            self.obb_copy_button,
            self.screenshot_button,
            self.info_button,
        ]
        self._sync_buttons()

    def _card(self, title_key: str, description_key: str):
        card = QFrame(objectName="Card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.setSpacing(9)
        title = QLabel(objectName="CardTitle")
        description = QLabel(objectName="CardCopy")
        description.setWordWrap(True)
        card_layout.addWidget(title)
        card_layout.addWidget(description)
        # Keep translation keys on the labels so language changes update them.
        title.setProperty("translation_key", title_key)
        description.setProperty("translation_key", description_key)
        return card, card_layout, title, description

    def set_language(self, language: str) -> None:
        self.language = language
        self.eyebrow.setText(self.t("toolbox.page.eyebrow"))
        self.title.setText(self.t("toolbox.page.title"))
        self.description.setText(self.t("toolbox.page.description"))
        for label in (
            self.apps_heading,
            self.apps_description,
            self.wireless_heading,
            self.wireless_description,
            self.obb_heading,
            self.obb_description,
            self.screenshot_heading,
            self.screenshot_description,
            self.info_heading,
            self.info_description,
        ):
            label.setText(self.t(label.property("translation_key")))
        self.apps_refresh_button.setText(self.t("toolbox.apps.refresh"))
        self.apps_uninstall_button.setText(self.t("toolbox.apps.uninstall"))
        self.apps_empty.setText(self.t("apps.empty"))
        self.wireless_ip_label.setText(self.t("toolbox.wireless.ip_label"))
        self.wireless_ip_edit.setPlaceholderText(self.t("toolbox.wireless.ip_placeholder"))
        self.wireless_enable_button.setText(self.t("wireless.enable"))
        self.wireless_connect_button.setText(self.t("toolbox.wireless.connect"))
        self.wireless_disconnect_button.setText(self.t("toolbox.wireless.disconnect"))
        self.obb_choose_button.setText(self.t("obb.choose"))
        self.obb_copy_button.setText(self.t("toolbox.obb.copy_button"))
        self.screenshot_button.setText(self.t("screenshot.take"))
        self.info_button.setText(self.t("toolbox.info.run"))
        self.status.setText(self.t(self.status_key, **self.status_values))
        if self.selected_obb is None:
            self.obb_file_status.clear()
        else:
            self.obb_file_status.setText(
                self.t(
                    "toolbox.obb.selected",
                    name=self.selected_obb.name,
                    package=self.obb_package,
                    version=self.obb_version,
                )
            )
        self._sync_buttons()

    def _set_status(self, key: str, **values: object) -> None:
        self.status_key = key
        self.status_values = values
        self.status.setText(self.t(key, **values))

    def _set_busy(self, busy: bool) -> None:
        for button in self.action_buttons:
            button.setEnabled(not busy)
        if not busy:
            self._sync_buttons()

    def _sync_buttons(self, *_args) -> None:
        busy = self.process.state() != QProcess.ProcessState.NotRunning
        has_ip = bool(self.wireless_ip_edit.text().strip())
        self.apps_refresh_button.setEnabled(not busy)
        self.apps_uninstall_button.setEnabled(
            not busy and self.apps_list.currentItem() is not None
        )
        self.wireless_enable_button.setEnabled(not busy)
        self.wireless_connect_button.setEnabled(not busy and has_ip)
        self.wireless_disconnect_button.setEnabled(not busy and has_ip)
        self.obb_choose_button.setEnabled(not busy)
        self.obb_copy_button.setEnabled(not busy and self.selected_obb is not None)
        self.screenshot_button.setEnabled(not busy)
        self.info_button.setEnabled(not busy)
        self.apps_empty.setVisible(self.apps_loaded and self.apps_list.count() == 0)

    def _find_adb(self) -> bool:
        configured = self.settings.load().get("adb_path")
        self.adb_path = find_adb(configured if isinstance(configured, str) else None)
        if self.adb_path is None:
            self._set_status("toolbox.status.adb_missing")
            return False
        return True

    def _begin(self, action: str) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self._set_status("toolbox.status.checking")
            return
        if not self._find_adb():
            return
        self.action = action
        self.serial = ""
        self.model = ""
        self._set_status("toolbox.status.checking")
        self._start_process("devices", ["devices", "-l"])

    def _start_process(self, stage: str, arguments: list[str]) -> None:
        if self.adb_path is None:
            self._set_status("toolbox.status.adb_missing")
            self._set_busy(False)
            return
        self.stage = stage
        self.stdout.clear()
        self.stderr.clear()
        self._set_busy(True)
        self.process.start(str(self.adb_path), arguments)

    def _read_stdout(self) -> None:
        self.stdout.extend(bytes(self.process.readAllStandardOutput()))

    def _read_stderr(self) -> None:
        self.stderr.extend(bytes(self.process.readAllStandardError()))

    def _output_text(self) -> str:
        self._read_stdout()
        self._read_stderr()
        return (bytes(self.stdout) + b"\n" + bytes(self.stderr)).decode(
            "utf-8", errors="replace"
        )

    def _on_process_finished(self, exit_code: int, exit_status: QProcess.ExitStatus) -> None:
        stage = self.stage
        if stage == "screenshot":
            self._read_stdout()
            self._read_stderr()
            output = ""
        else:
            output = self._output_text()
        success = exit_status == QProcess.ExitStatus.NormalExit and exit_code == 0
        self.stage = ""

        if stage == "devices":
            self._resolve_device(output, success)
        elif stage == "apps_list":
            if not success:
                self._set_status("toolbox.status.connection_error")
            else:
                self.apps_list.clear()
                for package in apps.parse_package_list(output):
                    self.apps_list.addItem(package)
                self.apps_loaded = True
                self._set_status("toolbox.status.apps_ready")
            self._set_busy(False)
        elif stage == "apps_uninstall":
            if success and apps.uninstall_succeeded(output):
                row = self.apps_list.currentRow()
                if row >= 0:
                    self.apps_list.takeItem(row)
                self._set_status("apps.uninstalled")
            else:
                self._set_status("apps.uninstall_failed")
            self._set_busy(False)
        elif stage == "wireless_ip":
            self._handle_wireless_ip(output, success)
        elif stage == "wireless_tcpip":
            if success:
                try:
                    arguments = wireless.build_connect_arguments(self.wifi_ip)
                except ValueError:
                    self._set_status("toolbox.status.wireless_connect_failed")
                    self._set_busy(False)
                else:
                    self._start_process("wireless_connect", arguments)
            else:
                self._set_status("toolbox.status.wireless_tcpip_failed")
                self._set_busy(False)
        elif stage == "wireless_connect":
            result = wireless.parse_connect_result(output)
            if success and result in ("connected", "already_connected"):
                self._set_status("toolbox.status.wireless_connected")
            else:
                self._set_status("toolbox.status.wireless_connect_failed")
            self._set_busy(False)
        elif stage == "wireless_disconnect":
            lowered = output.casefold()
            if success and "disconnected" in lowered and "failed" not in lowered:
                self._set_status("toolbox.status.wireless_disconnected")
            else:
                self._set_status("toolbox.status.wireless_disconnect_failed")
            self._set_busy(False)
        elif stage == "obb_mkdir":
            if success and self.selected_obb is not None:
                try:
                    arguments = obb.build_obb_push_arguments(self.serial, self.selected_obb)
                except (OSError, ValueError):
                    self._set_status("toolbox.status.obb_prepare_failed")
                    self._set_busy(False)
                else:
                    self._start_process("obb_push", arguments)
            else:
                self._set_status("toolbox.status.obb_prepare_failed")
                self._set_busy(False)
        elif stage == "obb_push":
            if success and obb.push_succeeded(output):
                self._set_status("obb.pushed")
            else:
                self._set_status("obb.failed")
            self._set_busy(False)
        elif stage == "screenshot":
            self._save_screenshot(success)
        elif stage.startswith("info:"):
            self._collect_info(stage.partition(":")[2], output if success else "")

    def _resolve_device(self, output: str, success: bool) -> None:
        if not success:
            self._set_status("toolbox.status.connection_error")
            self._clear_pending_uninstall()
            self._set_busy(False)
            return
        devices = parse_adb_devices(output)
        supported = [
            (device, identify_quest_model(device.model))
            for device in devices
            if identify_quest_model(device.model)
        ]
        if len(supported) > 1:
            self._set_status("toolbox.status.multiple")
            self._clear_pending_uninstall()
            self._set_busy(False)
            return
        if len(supported) == 1:
            device, model_id = supported[0]
            if device.state == "unauthorized":
                self._set_status("toolbox.status.unauthorized")
                self._clear_pending_uninstall()
                self._set_busy(False)
                return
            if device.state == "offline":
                self._set_status("toolbox.status.offline")
                self._clear_pending_uninstall()
                self._set_busy(False)
                return
            if device.state != "device" or model_id is None:
                self._set_status("toolbox.status.no_quest")
                self._clear_pending_uninstall()
                self._set_busy(False)
                return
            if self.action == "apps_uninstall" and device.serial != self.approved_serial:
                self._clear_pending_uninstall()
                self._set_status("toolbox.status.target_changed")
                self._set_busy(False)
                return
            self.serial = device.serial
            self.model = self.t(f"device.{model_id}")
            self._run_action()
            return
        if any(device.state == "unauthorized" for device in devices):
            self._set_status("toolbox.status.unauthorized")
        elif any(device.state == "offline" for device in devices):
            self._set_status("toolbox.status.offline")
        elif any(device.state == "device" for device in devices):
            self._set_status("toolbox.status.unsupported")
        else:
            self._set_status("toolbox.status.no_quest")
        self._clear_pending_uninstall()
        self._set_busy(False)

    def _clear_pending_uninstall(self) -> None:
        self.pending_package = ""
        self.approved_serial = ""

    def _run_action(self) -> None:
        try:
            if self.action == "apps_list":
                self._start_process("apps_list", apps.build_list_packages_arguments(self.serial))
            elif self.action == "apps_uninstall":
                self._start_process(
                    "apps_uninstall",
                    apps.build_uninstall_arguments(self.serial, self.pending_package),
                )
                self._clear_pending_uninstall()
            elif self.action == "wireless_enable":
                self._start_process("wireless_ip", wireless.build_get_ip_arguments(self.serial))
            elif self.action == "obb_copy":
                self._confirm_obb_copy()
            elif self.action == "screenshot":
                self._start_process("screenshot", screenshot.build_screenshot_arguments(self.serial))
            elif self.action == "device_info":
                self.info_index = 0
                self.info_values = {}
                self._run_next_info_check()
        except (ValueError, KeyError):
            self._set_status("toolbox.status.connection_error")
            self._set_busy(False)

    def _uninstall_selected(self) -> None:
        item = self.apps_list.currentItem()
        if item is None:
            self._set_status("toolbox.apps.none_selected")
            return
        package = item.text().strip()
        if apps.is_protected_package(package):
            self._set_status("apps.protected")
            return
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(self.t("apps.confirm_title"))
        dialog.setText(self.t("apps.confirm_body", package=package, model=self.model or self.t("toolbox.status.no_quest")))
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setButtonText(QMessageBox.StandardButton.Yes, self.t("common.yes"))
        dialog.setButtonText(QMessageBox.StandardButton.No, self.t("common.no"))
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            return
        self.pending_package = package
        self.approved_serial = self.serial
        self._begin("apps_uninstall")

    def _handle_wireless_ip(self, output: str, success: bool) -> None:
        address = wireless.parse_wifi_ip(output) if success else None
        if address is None:
            self._set_status("wireless.no_ip")
            self._set_busy(False)
            return
        self.wifi_ip = address
        self.wireless_ip_edit.setText(address)
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(self.t("wireless.title"))
        dialog.setText(self.t("wireless.confirm_body", model=self.model, port=wireless.DEFAULT_PORT))
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setButtonText(QMessageBox.StandardButton.Yes, self.t("common.yes"))
        dialog.setButtonText(QMessageBox.StandardButton.No, self.t("common.no"))
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            self._set_status("toolbox.status.cancelled")
            self._set_busy(False)
            return
        try:
            arguments = wireless.build_tcpip_arguments(self.serial)
        except ValueError:
            self._set_status("toolbox.status.connection_error")
            self._set_busy(False)
            return
        self._start_process("wireless_tcpip", arguments)

    def _connect_wireless(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        if not self._find_adb():
            return
        try:
            arguments = wireless.build_connect_arguments(self.wireless_ip_edit.text())
        except ValueError:
            self._set_status("wireless.failed")
            return
        self._start_process("wireless_connect", arguments)

    def _disconnect_wireless(self) -> None:
        if self.process.state() != QProcess.ProcessState.NotRunning:
            return
        if not self._find_adb():
            return
        try:
            arguments = wireless.build_disconnect_arguments(self.wireless_ip_edit.text())
        except ValueError:
            self._set_status("wireless.failed")
            return
        self._start_process("wireless_disconnect", arguments)

    def _choose_obb(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self,
            self.t("obb.choose"),
            "",
            self.t("toolbox.obb.filter"),
        )
        if not filename:
            return
        path = Path(filename)
        try:
            kind, version, package = obb.parse_obb_filename(path.name)
            if not path.is_file() or path.stat().st_size <= 0:
                raise OSError("OBB file is empty or missing")
        except (OSError, ValueError):
            self.selected_obb = None
            self.obb_file_status.setText(self.t("obb.invalid_name"))
            self._sync_buttons()
            return
        self.selected_obb = path
        self.obb_package = package
        self.obb_version = version
        self.obb_file_status.setText(
            self.t("toolbox.obb.selected", name=path.name, package=package, version=version)
        )
        self._sync_buttons()

    def _copy_obb(self) -> None:
        if self.selected_obb is None:
            return
        self._begin("obb_copy")

    def _confirm_obb_copy(self) -> None:
        if self.selected_obb is None:
            self._set_status("obb.invalid_name")
            self._set_busy(False)
            return
        try:
            if not self.selected_obb.is_file() or self.selected_obb.stat().st_size <= 0:
                raise OSError("OBB file is empty or missing")
            package = obb.parse_obb_filename(self.selected_obb.name)[2]
            mkdir_arguments = obb.build_obb_mkdir_arguments(self.serial, package)
        except (OSError, ValueError):
            self._set_status("toolbox.obb.choose_error")
            self._set_busy(False)
            return
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Icon.Warning)
        dialog.setWindowTitle(self.t("toolbox.obb.confirm_title"))
        dialog.setText(self.t("obb.confirm_body", name=self.selected_obb.name, package=package, model=self.model))
        dialog.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        dialog.setButtonText(QMessageBox.StandardButton.Yes, self.t("common.yes"))
        dialog.setButtonText(QMessageBox.StandardButton.No, self.t("common.no"))
        if dialog.exec() != QMessageBox.StandardButton.Yes:
            self._set_status("toolbox.status.cancelled")
            self._set_busy(False)
            return
        self._start_process("obb_mkdir", mkdir_arguments)

    def _take_screenshot(self) -> None:
        filename, _ = QFileDialog.getSaveFileName(
            self,
            self.t("screenshot.title"),
            "quest-screenshot.png",
            self.t("toolbox.screenshot.filter"),
        )
        if not filename:
            return
        self.screenshot_path = Path(filename)
        if self.screenshot_path.suffix.casefold() != ".png":
            self.screenshot_path = self.screenshot_path.with_suffix(".png")
        self._begin("screenshot")

    def _save_screenshot(self, process_succeeded: bool) -> None:
        target = getattr(self, "screenshot_path", None)
        data = bytes(self.stdout)
        if not process_succeeded or target is None or not screenshot.looks_like_png(data):
            self._set_status("screenshot.failed")
            self._set_busy(False)
            return
        try:
            target.write_bytes(data)
        except OSError:
            self._set_status("toolbox.status.screenshot_save_failed")
        else:
            self._set_status("toolbox.status.screenshot_saved", name=target.name)
        self._set_busy(False)

    def _run_next_info_check(self) -> None:
        if self.info_index >= len(INFO_ORDER):
            self._render_info()
            self._set_status("toolbox.status.device_info_ready")
            self._set_busy(False)
            return
        name = INFO_ORDER[self.info_index]
        try:
            arguments = device_info.build_info_arguments(self.serial, name)
        except (KeyError, ValueError):
            self.info_values[name] = None
            self.info_index += 1
            self._run_next_info_check()
            return
        self._start_process(f"info:{name}", arguments)

    def _collect_info(self, name: str, output: str) -> None:
        if name == "battery":
            self.info_values[name] = device_info.parse_battery_details(output)
        elif name == "meminfo":
            self.info_values[name] = device_info.parse_meminfo(output)
        elif name == "storage":
            self.info_values[name] = device_info.parse_storage(output)
        else:
            self.info_values[name] = device_info.parse_property(output)
        self.info_index += 1
        self._run_next_info_check()

    @staticmethod
    def _format_size(value: int | None) -> str:
        if value is None:
            return ""
        if value >= 1024**3:
            return f"{value / 1024**3:.1f} GiB"
        return f"{value / 1024**2:.0f} MiB"

    def _render_info(self) -> None:
        unavailable = self.t("toolbox.info.unavailable")
        battery = self.info_values.get("battery")
        memory = self.info_values.get("meminfo")
        storage = self.info_values.get("storage")
        lines: list[str] = []
        if isinstance(battery, device_info.BatteryDetails):
            charging = (
                self.t("toolbox.info.charge_unknown")
                if battery.charging is None
                else self.t("toolbox.info.charging" if battery.charging else "toolbox.info.not_charging")
            )
            lines.append(
                self.t(
                    "toolbox.info.battery",
                    level=battery.level if battery.level is not None else unavailable,
                    temperature=f"{battery.temperature_c:.1f}" if battery.temperature_c is not None else unavailable,
                    charging=charging,
                )
            )
        if isinstance(memory, device_info.MemoryDetails):
            lines.append(
                self.t(
                    "toolbox.info.memory",
                    available=self._format_size(memory.available_bytes) or unavailable,
                    total=self._format_size(memory.total_bytes) or unavailable,
                )
            )
        if isinstance(storage, device_info.StorageDetails):
            lines.append(
                self.t(
                    "toolbox.info.storage",
                    available=self._format_size(storage.available_bytes),
                    used=storage.used_percent,
                )
            )
        for key, translation in (("firmware", "toolbox.info.firmware"), ("sdk", "toolbox.info.sdk")):
            value = self.info_values.get(key)
            lines.append(self.t(translation, value=value or unavailable))
        battery_value = battery if isinstance(battery, device_info.BatteryDetails) else None
        storage_value = storage if isinstance(storage, device_info.StorageDetails) else None
        hints = device_info.health_hints(battery_value, storage_value)
        if hints:
            lines.append(self.t("toolbox.info.hints"))
            lines.extend(self.t(f"toolbox.hint.{hint}") for hint in hints)
        self.info_result.setText("\n".join(lines))

    def _on_process_timeout(self) -> None:
        stage = self.stage
        self.stage = ""
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
        if stage.startswith("info:"):
            self._collect_info(stage.partition(":")[2], "")
            return
        if stage == "devices":
            self._clear_pending_uninstall()
        if stage == "wireless_connect":
            self._set_status("wireless.timeout")
        elif stage == "obb_push":
            self._set_status("obb.failed")
        else:
            self._set_status("connection.timeout")
        self._set_busy(False)

    def _on_process_error(self, _error: QProcess.ProcessError) -> None:
        self.timeout_timer.stop()
        stage = self.stage
        if not stage:
            return
        self.stage = ""
        if stage.startswith("info:"):
            self._collect_info(stage.partition(":")[2], "")
            return
        if stage == "devices":
            self._clear_pending_uninstall()
        if stage == "screenshot":
            self._set_status("screenshot.failed")
        elif stage == "wireless_tcpip":
            self._set_status("toolbox.status.wireless_tcpip_failed")
        elif stage == "wireless_connect":
            self._set_status("toolbox.status.wireless_connect_failed")
        elif stage == "wireless_disconnect":
            self._set_status("toolbox.status.wireless_disconnect_failed")
        elif stage == "obb_mkdir":
            self._set_status("toolbox.status.obb_prepare_failed")
        elif stage == "obb_push":
            self._set_status("obb.failed")
        elif stage == "apps_uninstall":
            self._set_status("apps.uninstall_failed")
        else:
            self._set_status("toolbox.status.connection_error")
        self._set_busy(False)
