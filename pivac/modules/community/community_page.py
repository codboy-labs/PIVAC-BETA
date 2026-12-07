"""Verified resource directory with configurable community links."""

from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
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
from pivac.modules.community.resources import validate_web_link


VERIFIED_RESOURCES = (
    ("community.vrgames_title", "community.vrgames_copy", "https://t.me/VRGamesRUS"),
    ("community.vrcomm_title", "community.vrcomm_copy", "https://vrcomm.ru/"),
    ("community.vrhotspot_title", "community.vrhotspot_copy", "https://github.com/josethevrtech/VRhotspot"),
    ("community.vpn_title", "community.vpn_copy", "https://www.meta.com/experiences/nordvpn-fast-and-private-vpn/25589220430673899/"),
    ("community.meta_policy_title", "community.meta_policy_copy", "https://developers.meta.com/vr/policy/app-policies/"),
    ("community.adb_docs_title", "community.adb_docs_copy", "https://developer.android.com/tools/adb"),
)


class CommunityPage(QWidget):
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
        self.custom_status_key: str | None = None
        self.resource_widgets: list[tuple[QLabel, QLabel, QPushButton, tuple[str, str, str]]] = []
        self._build()
        self._render_custom_links()
        self.set_language(language)

    def t(self, key: str, **values: object) -> str:
        return self.catalog.text(self.language, key, **values)

    def _build(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 8, 20)
        outer.setSpacing(15)
        self.eyebrow = QLabel(objectName="Eyebrow")
        self.title = QLabel(objectName="HeroTitle")
        self.title.setWordWrap(True)
        self.description = QLabel(objectName="HeroCopy")
        self.description.setWordWrap(True)
        outer.addWidget(self.eyebrow)
        outer.addWidget(self.title)
        outer.addWidget(self.description)

        self.source_note = QLabel(objectName="Muted")
        self.source_note.setWordWrap(True)
        outer.addWidget(self.source_note)
        for item in VERIFIED_RESOURCES:
            card = QFrame(objectName="Card")
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 13, 16, 13)
            text_col = QVBoxLayout()
            title_label = QLabel(objectName="CardTitle")
            copy_label = QLabel(objectName="CardCopy")
            copy_label.setWordWrap(True)
            text_col.addWidget(title_label)
            text_col.addWidget(copy_label)
            row.addLayout(text_col, 1)
            button = QPushButton()
            button.clicked.connect(lambda _checked=False, url=item[2]: QDesktopServices.openUrl(QUrl(url)))
            row.addWidget(button, 0)
            outer.addWidget(card)
            self.resource_widgets.append((title_label, copy_label, button, item))

        custom = QFrame(objectName="HeroCard")
        custom_layout = QVBoxLayout(custom)
        custom_layout.setContentsMargins(18, 16, 18, 16)
        custom_layout.setSpacing(10)
        self.custom_title = QLabel(objectName="CardTitle")
        self.custom_copy = QLabel(objectName="CardCopy")
        self.custom_copy.setWordWrap(True)
        custom_layout.addWidget(self.custom_title)
        custom_layout.addWidget(self.custom_copy)
        form = QHBoxLayout()
        self.title_input = QLineEdit()
        self.url_input = QLineEdit()
        self.add_button = QPushButton(objectName="PrimaryButton")
        self.add_button.clicked.connect(self._add_custom_link)
        form.addWidget(self.title_input, 1)
        form.addWidget(self.url_input, 2)
        form.addWidget(self.add_button, 0)
        custom_layout.addLayout(form)
        self.custom_status = QLabel(objectName="Muted")
        self.custom_status.setWordWrap(True)
        custom_layout.addWidget(self.custom_status)
        self.custom_links_layout = QVBoxLayout()
        self.custom_links_layout.setSpacing(7)
        custom_layout.addLayout(self.custom_links_layout)
        outer.addWidget(custom)
        outer.addStretch(1)

    def set_language(self, language: str) -> None:
        self.language = language
        self.eyebrow.setText(self.t("feature.community.eyebrow"))
        self.title.setText(self.t("feature.community.title"))
        self.description.setText(self.t("feature.community.description"))
        self.source_note.setText(self.t("community.sources_note"))
        for title, copy, button, item in self.resource_widgets:
            title.setText(self.t(item[0]))
            copy.setText(self.t(item[1]))
            button.setText(self.t("community.open_resource"))
        self.custom_title.setText(self.t("community.custom_title"))
        self.custom_copy.setText(self.t("community.custom_copy"))
        self.title_input.setPlaceholderText(self.t("community.title_placeholder"))
        self.url_input.setPlaceholderText(self.t("community.url_placeholder"))
        self.add_button.setText(self.t("community.add_link"))
        if self.custom_status_key:
            self.custom_status.setText(self.t(self.custom_status_key))
        self._render_custom_links()

    def _add_custom_link(self) -> None:
        try:
            title, url = validate_web_link(self.title_input.text(), self.url_input.text())
            links = self.settings.load_community_links()
            if any(item["url"] == url for item in links):
                self._set_custom_status("community.duplicate_link")
                return
            links.append({"title": title, "url": url})
            self.settings.save_community_links(links)
        except ValueError:
            self._set_custom_status("community.invalid_link")
            return
        except OSError:
            self._set_custom_status("community.save_error")
            return
        self.title_input.clear()
        self.url_input.clear()
        self._set_custom_status("community.link_added")
        self._render_custom_links()

    def _set_custom_status(self, key: str) -> None:
        self.custom_status_key = key
        self.custom_status.setText(self.t(key))

    def _render_custom_links(self) -> None:
        if not hasattr(self, "custom_links_layout"):
            return
        while self.custom_links_layout.count():
            item = self.custom_links_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for index, link in enumerate(self.settings.load_community_links()):
            row = QFrame(objectName="Card")
            row_layout = QHBoxLayout(row)
            label = QLabel(link["title"], objectName="CardCopy")
            label.setWordWrap(True)
            open_button = QPushButton(self.t("community.open_resource"))
            open_button.clicked.connect(
                lambda _checked=False, url=link["url"]: QDesktopServices.openUrl(QUrl(url))
            )
            remove_button = QPushButton(self.t("community.remove_link"))
            remove_button.clicked.connect(lambda _checked=False, target=index: self._remove_link(target))
            row_layout.addWidget(label, 1)
            row_layout.addWidget(open_button)
            row_layout.addWidget(remove_button)
            self.custom_links_layout.addWidget(row)

    def _remove_link(self, index: int) -> None:
        links = self.settings.load_community_links()
        if index < 0 or index >= len(links):
            return
        links.pop(index)
        try:
            self.settings.save_community_links(links)
        except OSError:
            QMessageBox.warning(self, self.t("community.error_title"), self.t("community.save_error"))
            return
        self._render_custom_links()
