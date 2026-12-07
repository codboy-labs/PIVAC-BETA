"""Main application window and top-level navigation."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QInputDialog,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from pivac import __version__
from pivac.core.settings import SettingsStore
from pivac.localization.catalog import TranslationCatalog
from pivac.ui.pages import PAGE_TITLES, build_page
from pivac.ui.welcome_page import WelcomePage


NAVIGATION = (
    ("home", "nav.home"),
    ("ready", "nav.ready"),
    ("connection", "nav.connection"),
    ("install", "nav.install"),
    ("diagnostics", "nav.diagnostics"),
    ("community", "nav.community"),
    ("toolbox", "nav.toolbox"),
)
DEVELOPER_ACCESS_PIN = "2491"


class MainWindow(QMainWindow):
    def __init__(
        self,
        catalog: TranslationCatalog,
        settings: SettingsStore,
    ) -> None:
        super().__init__()
        self.catalog = catalog
        self.settings = settings
        self.language = settings.load().get("language", "ru")
        self.detected_model_id: str | None = None
        self.developer_mode = False
        self.current_route = "home"
        self.nav_buttons: dict[str, QPushButton] = {}
        self.language_buttons: dict[str, QPushButton] = {}
        self.setMinimumSize(920, 660)
        self.resize(1180, 800)
        self.screen_stack = QStackedWidget()
        self.setCentralWidget(self.screen_stack)
        self.welcome_page = WelcomePage(self.catalog, self.language, self.settings)
        self.welcome_page.language_requested.connect(self._set_language)
        self.welcome_page.headset_detected.connect(self._on_headset_detected)
        self.welcome_page.developer_access_requested.connect(self._request_developer_access)
        self.screen_stack.addWidget(self.welcome_page)
        self.main_shell = self._build_shell()
        self.screen_stack.addWidget(self.main_shell)
        self.screen_stack.setCurrentWidget(self.welcome_page)
        self._render_language()

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build_shell(self) -> QWidget:
        root = QWidget(objectName="Root")
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.sidebar = QWidget(objectName="Sidebar")
        self.sidebar.setFixedWidth(235)
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(19, 24, 16, 18)
        self.sidebar_layout.setSpacing(8)

        self.logo_label = QLabel()
        self.logo_label.setObjectName("BrandMark")
        self.tagline_label = QLabel()
        self.tagline_label.setObjectName("Tagline")
        self.tagline_label.setWordWrap(True)
        self.sidebar_layout.addWidget(self.logo_label)
        self.sidebar_layout.addWidget(self.tagline_label)
        self.sidebar_layout.addSpacing(28)
        self.group_label = QLabel()
        self.group_label.setObjectName("SectionLabel")
        self.sidebar_layout.addWidget(self.group_label)
        self.sidebar_layout.addSpacing(5)

        for route, key in NAVIGATION:
            button = QPushButton()
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, selected=route: self._navigate(selected))
            self.nav_buttons[route] = button
            self.sidebar_layout.addWidget(button)

        self.sidebar_layout.addStretch(1)
        self.footer_line = QFrame(objectName="AccentLine")
        self.footer_line.setFixedSize(38, 3)
        self.sidebar_layout.addWidget(self.footer_line)
        self.footer_status = QLabel()
        self.footer_status.setObjectName("Eyebrow")
        self.footer_version = QLabel()
        self.footer_version.setObjectName("Muted")
        self.sidebar_layout.addWidget(self.footer_status)
        self.sidebar_layout.addWidget(self.footer_version)

        root_layout.addWidget(self.sidebar)

        content = QWidget(objectName="Content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 18, 28, 0)
        content_layout.setSpacing(15)
        top_bar = QHBoxLayout()
        self.page_title = QLabel()
        self.page_title.setObjectName("PageTitle")
        self.header_eyebrow = QLabel()
        self.header_eyebrow.setObjectName("SectionLabel")
        header_text = QVBoxLayout()
        header_text.setSpacing(2)
        header_text.addWidget(self.header_eyebrow)
        header_text.addWidget(self.page_title)
        top_bar.addLayout(header_text)
        top_bar.addStretch(1)

        self.language_label = QLabel()
        self.language_label.setObjectName("Muted")
        top_bar.addWidget(self.language_label)
        for language, label in (("ru", "RU"), ("en", "EN")):
            button = QPushButton(label)
            button.setObjectName("LanguageButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, selected=language: self._set_language(selected))
            self.language_buttons[language] = button
            top_bar.addWidget(button)
        content_layout.addLayout(top_bar)

        self.stack = QStackedWidget()
        self.page_scroll = QScrollArea()
        self.page_scroll.setWidgetResizable(True)
        self.page_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.page_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.page_scroll.setWidget(self.stack)
        content_layout.addWidget(self.page_scroll, 1)
        root_layout.addWidget(content, 1)
        self._rebuild_pages()
        self._update_title()
        return root

    def _rebuild_pages(self) -> None:
        while self.stack.count():
            page = self.stack.widget(0)
            self.stack.removeWidget(page)
            page.deleteLater()
        self.pages: dict[str, QWidget] = {}
        for route, _key in NAVIGATION:
            page = build_page(
                route,
                self.catalog,
                self.language,
                self.detected_model_id,
                self.settings,
                self.developer_mode,
            )
            if hasattr(page, "navigate"):
                page.navigate.connect(self._navigate)
            self.pages[route] = page
            self.stack.addWidget(page)
        self._navigate(self.current_route)

    def _navigate(self, route: str) -> None:
        if route == "welcome":
            self.screen_stack.setCurrentWidget(self.welcome_page)
            return
        if route not in getattr(self, "pages", {}):
            return
        self.current_route = route
        self.stack.setCurrentWidget(self.pages[route])
        for name, button in self.nav_buttons.items():
            button.setChecked(name == route)
        self._update_title()

    def _set_language(self, language: str) -> None:
        if language == self.language:
            return
        try:
            self.settings.save_language(language)
        except OSError:
            QMessageBox.warning(
                self,
                self.t("settings.error_title"),
                self.t("settings.error_body"),
            )
            self.language_buttons[self.language].setChecked(True)
            return
        self.language = language
        self._render_language()
        for page in self.pages.values():
            set_language = getattr(page, "set_language", None)
            if callable(set_language):
                set_language(language)

    def _on_headset_detected(self, model_id: str) -> None:
        self.detected_model_id = model_id
        self.developer_mode = False
        self._rebuild_pages()
        self.screen_stack.setCurrentWidget(self.main_shell)
        self._navigate("home")

    def _request_developer_access(self) -> None:
        pin, accepted = QInputDialog.getText(
            self,
            self.t("developer.pin_title"),
            self.t("developer.pin_prompt"),
            QLineEdit.EchoMode.Password,
        )
        if not accepted:
            return
        if pin != DEVELOPER_ACCESS_PIN:
            QMessageBox.warning(
                self,
                self.t("developer.pin_title"),
                self.t("developer.pin_invalid"),
            )
            return
        self.welcome_page._stop_scan()
        self.detected_model_id = None
        self.developer_mode = True
        self._rebuild_pages()
        self.screen_stack.setCurrentWidget(self.main_shell)
        self._navigate("home")

    def _render_language(self) -> None:
        self.setWindowTitle(f"PIVAC BETA {__version__} — {self.t('app.tagline')}")
        self.welcome_page.set_language(self.language)
        self.logo_label.setText("PIVAC BETA")
        self.tagline_label.setText(self.t("app.tagline"))
        self.group_label.setText(self.t("nav.group"))
        for route, key in NAVIGATION:
            self.nav_buttons[route].setText(self.t(key))
        self.header_eyebrow.setText(self.t("header.eyebrow"))
        self.language_label.setText(self.t("language.label"))
        for language, button in self.language_buttons.items():
            button.setChecked(language == self.language)
        self.footer_status.setText(self.t("footer.status"))
        self.footer_version.setText(self.t("app.version", version=__version__))
        self._update_title()

    def _update_title(self) -> None:
        key = PAGE_TITLES.get(self.current_route, "nav.home")
        self.page_title.setText(self.t(key))
