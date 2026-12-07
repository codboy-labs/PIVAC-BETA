"""Dashboard and planned-module overview pages."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pivac.localization.catalog import TranslationCatalog
from pivac.core.settings import SettingsStore
from pivac.modules.community.community_page import CommunityPage
from pivac.modules.connection_manager.connection_page import ConnectionPage
from pivac.modules.connection_manager.ready_page import QuestReadyPage
from pivac.modules.installation_assistant.installation_page import InstallationPage
from pivac.modules.troubleshooting.diagnostics_page import DiagnosticsPage
from pivac.modules.toolbox.toolbox_page import ToolboxPage


MODULES = (
    ("ready", "dashboard.card_ready_title", "dashboard.card_ready_text", "R"),
    ("install", "dashboard.card_install_title", "dashboard.card_install_text", "C"),
    ("diagnostics", "dashboard.card_diagnostics_title", "dashboard.card_diagnostics_text", "D"),
    ("community", "dashboard.card_community_title", "dashboard.card_community_text", "E"),
    ("toolbox", "dashboard.card_toolbox_title", "dashboard.card_toolbox_text", "T"),
)


class DashboardPage(QWidget):
    navigate = Signal(str)

    def __init__(
        self,
        catalog: TranslationCatalog,
        language: str,
        detected_model_id: str | None = None,
        developer_mode: bool = False,
    ) -> None:
        super().__init__()
        self.catalog = catalog
        self.language = language
        self.detected_model_id = detected_model_id
        self.developer_mode = developer_mode
        self._build()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 8, 20)
        outer.setSpacing(22)

        hero = QFrame(objectName="HeroCard")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(28, 26, 28, 26)
        hero_layout.setSpacing(24)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(11)
        self.eyebrow = QLabel(self.t("dashboard.kicker"), objectName="Eyebrow")
        self.hero_title = QLabel(self.t("dashboard.title"), objectName="HeroTitle")
        self.hero_title.setWordWrap(True)
        self.hero_description = QLabel(self.t("dashboard.description"), objectName="HeroCopy")
        self.hero_description.setWordWrap(True)
        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.ready_button = QPushButton(self.t("dashboard.primary_action"), objectName="PrimaryButton")
        self.ready_button.clicked.connect(lambda: self.navigate.emit("ready"))
        self.connection_button = QPushButton(self.t("dashboard.secondary_action"))
        self.connection_button.clicked.connect(lambda: self.navigate.emit("connection"))
        actions.addWidget(self.ready_button)
        actions.addWidget(self.connection_button)
        actions.addStretch(1)
        hero_text.addWidget(self.eyebrow)
        hero_text.addWidget(self.hero_title)
        hero_text.addWidget(self.hero_description)
        hero_text.addSpacing(5)
        hero_text.addLayout(actions)
        hero_layout.addLayout(hero_text, 1)

        status = QFrame(objectName="Card")
        status.setMinimumWidth(210)
        status_layout = QVBoxLayout(status)
        status_layout.setContentsMargins(18, 18, 18, 18)
        status_layout.setSpacing(10)
        status_header = QHBoxLayout()
        dot = QLabel("●", objectName="StatusDot")
        status_header.addWidget(dot)
        self.status_title = QLabel(self.t("dashboard.status_title"), objectName="CardTitle")
        status_header.addWidget(self.status_title)
        status_header.addStretch(1)
        if self.developer_mode:
            state_text = self.t("dashboard.developer_status")
            note_text = self.t("dashboard.developer_status_note")
        elif self.detected_model_id:
            model_name = self.t(f"device.{self.detected_model_id}")
            state_text = self.t("dashboard.status_detected", model=model_name)
            note_text = self.t("dashboard.status_detected_note")
        else:
            state_text = self.t("dashboard.status_value")
            note_text = self.t("dashboard.status_note")
        self.status_value = QLabel(state_text, objectName="CardTitle")
        self.status_note = QLabel(note_text, objectName="CardCopy")
        self.status_note.setWordWrap(True)
        status_layout.addLayout(status_header)
        status_layout.addWidget(self.status_value)
        status_layout.addWidget(self.status_note)
        status_layout.addStretch(1)
        hero_layout.addWidget(status)
        outer.addWidget(hero)

        section_header = QHBoxLayout()
        section_title = QVBoxLayout()
        self.modules_title = QLabel(self.t("dashboard.modules_title"), objectName="CardTitle")
        self.modules_title.setStyleSheet("font-size: 16pt;")
        self.modules_subtitle = QLabel(self.t("dashboard.modules_subtitle"), objectName="Muted")
        section_title.addWidget(self.modules_title)
        section_title.addWidget(self.modules_subtitle)
        section_header.addLayout(section_title)
        section_header.addStretch(1)
        outer.addLayout(section_header)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.card_widgets = []
        for index, (route, title_key, copy_key, module_letter) in enumerate(MODULES):
            card = self._module_card(route, title_key, copy_key, module_letter)
            grid.addWidget(card, index // 2, index % 2)
        outer.addLayout(grid)
        outer.addStretch(1)

    def _module_card(self, route: str, title_key: str, copy_key: str, letter: str) -> QFrame:
        card = QFrame(objectName="Card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 17, 18, 16)
        layout.setSpacing(10)
        top = QHBoxLayout()
        icon = QLabel(letter, objectName="ModuleTag")
        title = QLabel(self.t(title_key), objectName="CardTitle")
        title.setWordWrap(True)
        top.addWidget(icon, 0, Qt.AlignmentFlag.AlignTop)
        top.addWidget(title, 1)
        layout.addLayout(top)
        description = QLabel(self.t(copy_key), objectName="CardCopy")
        description.setWordWrap(True)
        layout.addWidget(description)
        button = QPushButton(self.t("dashboard.open_section"))
        button.clicked.connect(lambda: self.navigate.emit(route))
        layout.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft)
        self.card_widgets.append((icon, title, description, button, route, title_key, copy_key))
        return card

    def set_language(self, language: str) -> None:
        self.language = language
        self.eyebrow.setText(self.t("dashboard.kicker"))
        self.hero_title.setText(self.t("dashboard.title"))
        self.hero_description.setText(self.t("dashboard.description"))
        self.ready_button.setText(self.t("dashboard.primary_action"))
        self.connection_button.setText(self.t("dashboard.secondary_action"))
        self.status_title.setText(self.t("dashboard.status_title"))
        if self.developer_mode:
            self.status_value.setText(self.t("dashboard.developer_status"))
            self.status_note.setText(self.t("dashboard.developer_status_note"))
        elif self.detected_model_id:
            model_name = self.t(f"device.{self.detected_model_id}")
            self.status_value.setText(self.t("dashboard.status_detected", model=model_name))
            self.status_note.setText(self.t("dashboard.status_detected_note"))
        else:
            self.status_value.setText(self.t("dashboard.status_value"))
            self.status_note.setText(self.t("dashboard.status_note"))
        self.modules_title.setText(self.t("dashboard.modules_title"))
        self.modules_subtitle.setText(self.t("dashboard.modules_subtitle"))
        for icon, title, description, button, route, title_key, copy_key in self.card_widgets:
            title.setText(self.t(title_key))
            description.setText(self.t(copy_key))
            button.setText(self.t("dashboard.open_section"))


class FeaturePage(QWidget):
    navigate = Signal(str)

    def __init__(
        self,
        catalog: TranslationCatalog,
        language: str,
        route: str,
        title_key: str,
    ) -> None:
        super().__init__()
        self.catalog = catalog
        self.language = language
        self.route = route
        self.title_key = title_key
        self._build()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 8, 20)
        layout.setSpacing(18)

        banner = QFrame(objectName="HeroCard")
        banner_layout = QVBoxLayout(banner)
        banner_layout.setContentsMargins(28, 27, 28, 27)
        banner_layout.setSpacing(13)
        banner_layout.addWidget(QLabel(self.t(f"feature.{self.route}.eyebrow"), objectName="Eyebrow"))
        title = QLabel(self.t(self.title_key), objectName="HeroTitle")
        title.setWordWrap(True)
        banner_layout.addWidget(title)
        description = QLabel(self.t(f"feature.{self.route}.description"), objectName="HeroCopy")
        description.setWordWrap(True)
        banner_layout.addWidget(description)
        banner_layout.addWidget(QLabel(self.t("feature.coming_soon"), objectName="Chip"), 0, Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(banner)

        details = QFrame(objectName="Card")
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(22, 21, 22, 20)
        details_layout.setSpacing(16)
        for index in range(1, 4):
            row = QHBoxLayout()
            marker = QLabel("✦", objectName="Eyebrow")
            marker.setFixedWidth(20)
            text = QLabel(self.t(f"feature.{self.route}.detail{index}"), objectName="CardCopy")
            text.setWordWrap(True)
            row.addWidget(marker, 0, Qt.AlignmentFlag.AlignTop)
            row.addWidget(text, 1)
            details_layout.addLayout(row)
        layout.addWidget(details)

        if self.route == "connection":
            search_again = QPushButton(
                self.t("connection.search_again"), objectName="PrimaryButton"
            )
            search_again.clicked.connect(lambda: self.navigate.emit("welcome"))
            layout.addWidget(search_again, 0, Qt.AlignmentFlag.AlignLeft)

        back = QPushButton(self.t("feature.back_home"))
        back.clicked.connect(lambda: self.navigate.emit("home"))
        layout.addWidget(back, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)


PAGE_TITLES = {
    "home": "nav.home",
    "ready": "feature.ready.title",
    "connection": "feature.connection.title",
    "install": "feature.install.title",
    "diagnostics": "feature.diagnostics.title",
    "community": "feature.community.title",
    "toolbox": "toolbox.page.title",
}


def build_page(
    route: str,
    catalog: TranslationCatalog,
    language: str,
    detected_model_id: str | None = None,
    settings: SettingsStore | None = None,
    developer_mode: bool = False,
) -> QWidget:
    settings = settings or SettingsStore()
    if route == "home":
        return DashboardPage(catalog, language, detected_model_id, developer_mode)
    if route == "ready":
        return QuestReadyPage(catalog, language, settings)
    if route == "connection":
        return ConnectionPage(catalog, language, settings)
    if route == "install":
        return InstallationPage(catalog, language, settings)
    if route == "diagnostics":
        return DiagnosticsPage(catalog, language, settings)
    if route == "community":
        return CommunityPage(catalog, language, settings)
    if route == "toolbox":
        return ToolboxPage(catalog, language, settings)
    return FeaturePage(catalog, language, route, PAGE_TITLES[route])
