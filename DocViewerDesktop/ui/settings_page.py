import unicodedata

from PySide6.QtCore import QSignalBlocker, Signal, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QKeySequenceEdit, QLabel,
    QLineEdit, QListWidget, QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget,
)

from config.shortcuts import DEFAULT_SHORTCUTS, SHORTCUT_GROUPS
from config.translations import PORTUGUESE, tr
from ui.themes import THEME_CHOICES


def search_text(text):
    return "".join(character for character in unicodedata.normalize("NFKD", text.casefold())
                   if not unicodedata.combining(character))


def searchable_labels(*labels):
    return " ".join(" ".join((label, tr(label), PORTUGUESE.get(label, ""))) for label in labels)


class ShortcutRow(QWidget):
    edited = Signal(str, str)
    restore_requested = Signal(str)

    def __init__(self, action_id, title, default):
        super().__init__()
        self.action_id, self.title, self.default = action_id, title, default
        self.setObjectName("shortcutRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 12)
        layout.setSpacing(6)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.default_label = QLabel()
        self.default_label.setObjectName("shortcutDefault")
        layout.addWidget(self.label)
        controls = QHBoxLayout()
        controls.setSpacing(8)
        controls.addWidget(self.default_label, 1)
        self.key_edit = QKeySequenceEdit()
        self.key_edit.setMaximumSequenceLength(1)
        self.key_edit.setClearButtonEnabled(True)
        self.key_edit.setMinimumHeight(34)
        self.label.setBuddy(self.key_edit)
        self.restore_button = QPushButton()
        self.restore_button.setObjectName("restoreShortcut")
        self.restore_button.setFixedSize(96, 34)
        controls.addWidget(self.key_edit, 1)
        controls.addWidget(self.restore_button)
        layout.addLayout(controls)
        self.error = QLabel()
        self.error.setObjectName("shortcutError")
        self.error.setWordWrap(True)
        self.error.hide()
        self.error_source = None
        layout.addWidget(self.error)
        self.key_edit.editingFinished.connect(self._editing_finished)
        self.key_edit.findChild(QLineEdit).textEdited.connect(self._text_edited)
        self.restore_button.clicked.connect(lambda: self.restore_requested.emit(self.action_id))
        self.set_sequence(default)
        self.retranslate()

    def _editing_finished(self):
        keys = self.key_edit.keySequence().toString(QKeySequence.SequenceFormat.PortableText)
        self.edited.emit(self.action_id, keys)

    def _text_edited(self, text):
        if not text:
            self.edited.emit(self.action_id, "")

    def set_sequence(self, keys):
        with QSignalBlocker(self.key_edit):
            self.key_edit.setKeySequence(QKeySequence(keys))
        self.restore_button.setEnabled(keys != self.default)

    def set_error(self, message=None, **values):
        self.error_source = (message, values) if message else None
        self.error.setVisible(bool(message))
        if message:
            self.error.setText(tr(message, **{key: tr(value) if key == "action" else value
                                             for key, value in values.items()}))

    def retranslate(self):
        self.label.setText(tr(self.title))
        self.default_label.setText(tr("Default: {keys}", keys=QKeySequence(self.default).toString()))
        self.restore_button.setText(tr("Restore"))
        self.restore_button.setToolTip(tr("Restore default shortcut"))
        self.key_edit.setAccessibleName(tr(self.title))
        self.key_edit.findChild(QLineEdit).setPlaceholderText(tr("Press shortcut"))
        if self.error_source:
            message, values = self.error_source
            self.set_error(message, **values)


class SettingsPage(QWidget):
    theme_changed = Signal(str)
    language_changed = Signal(str)
    shortcut_changed = Signal(str, str)
    shortcut_restored = Signal(str)
    shortcuts_restored = Signal()
    back_requested = Signal()

    SECTION_IDS = ("appearance", "language", "shortcuts")
    SECTION_TITLES = ("Appearance", "Language", "Shortcuts")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.bindings = dict(DEFAULT_SHORTCUTS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)
        heading = QVBoxLayout()
        heading.setSpacing(4)
        self.title = QLabel()
        self.title.setObjectName("settingsTitle")
        self.subtitle = QLabel()
        self.subtitle.setObjectName("settingsSubtitle")
        heading.addWidget(self.title)
        heading.addWidget(self.subtitle)
        layout.addLayout(heading)
        self.search = QLineEdit()
        self.search.setObjectName("settingsSearch")
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(36)
        layout.addWidget(self.search)

        body = QHBoxLayout()
        body.setSpacing(16)
        self.navigation = QListWidget()
        self.navigation.setObjectName("settingsNavigation")
        self.navigation.setFixedWidth(140)
        for title in self.SECTION_TITLES:
            self.navigation.addItem(tr(title))
        self.sections = QStackedWidget()
        self.sections.setObjectName("settingsSections")
        body.addWidget(self.navigation)
        body.addWidget(self.sections, 1)
        layout.addLayout(body, 1)

        self.appearance_group = QGroupBox()
        appearance = self._form(self.appearance_group)
        self.theme_label = QLabel()
        self.theme_combo = QComboBox()
        self.theme_combo.setMinimumHeight(36)
        for theme_id, title, description in THEME_CHOICES:
            self.theme_combo.addItem(tr(title), theme_id)
        self.theme_description = QLabel()
        self.theme_description.setWordWrap(True)
        appearance.addRow(self.theme_label, self.theme_combo)
        appearance.addRow(self.theme_description)
        self.sections.addWidget(self._section(self.appearance_group))

        self.language_group = QGroupBox()
        language = self._form(self.language_group)
        self.language_label = QLabel()
        self.language_combo = QComboBox()
        self.language_combo.setMinimumHeight(36)
        self.language_combo.addItem("Português", "pt_BR")
        self.language_combo.addItem("English", "en")
        language.addRow(self.language_label, self.language_combo)
        self.sections.addWidget(self._section(self.language_group))

        self.shortcuts_group = QGroupBox()
        shortcuts = QVBoxLayout(self.shortcuts_group)
        shortcuts.setContentsMargins(16, 24, 16, 16)
        shortcuts.setSpacing(14)
        self.shortcuts_hint = QLabel()
        self.shortcuts_hint.setWordWrap(True)
        shortcuts.addWidget(self.shortcuts_hint)
        self.shortcut_rows = {}
        self.shortcut_groups = {}
        for name, commands in SHORTCUT_GROUPS.items():
            group = QGroupBox()
            self.shortcut_groups[name] = group
            rows = QVBoxLayout(group)
            rows.setContentsMargins(12, 24, 12, 4)
            shortcuts.addWidget(group)
            for action_id, title, default in commands:
                row = ShortcutRow(action_id, title, default)
                row.edited.connect(self.shortcut_changed.emit)
                row.restore_requested.connect(self.shortcut_restored.emit)
                self.shortcut_rows[action_id] = row
                rows.addWidget(row)
        self.restore_all_button = QPushButton()
        self.restore_all_button.setObjectName("restoreAllShortcuts")
        self.restore_all_button.setMinimumHeight(36)
        self.restore_all_button.clicked.connect(self.shortcuts_restored.emit)
        shortcuts.addWidget(self.restore_all_button)
        self.sections.addWidget(self._section(self.shortcuts_group))

        self.no_results = QLabel()
        self.no_results.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.no_results.setWordWrap(True)
        self.sections.addWidget(self.no_results)

        footer = QHBoxLayout()
        footer.setSpacing(16)
        self.back_button = QPushButton()
        self.back_button.setObjectName("backToEditor")
        self.back_button.setMinimumHeight(36)
        self.back_button.setMaximumWidth(180)
        self.back_button.clicked.connect(self.back_requested.emit)
        footer.addWidget(self.back_button)
        self.save_status = QLabel()
        self.save_status.setWordWrap(True)
        self.save_failed = False
        footer.addWidget(self.save_status, 1)
        layout.addLayout(footer)

        self.navigation.currentRowChanged.connect(self.sections.setCurrentIndex)
        self.search.textChanged.connect(self._filter)
        self.theme_combo.currentIndexChanged.connect(self._theme_selected)
        self.language_combo.currentIndexChanged.connect(
            lambda: self.language_changed.emit(self.language_combo.currentData())
        )
        self.navigation.setCurrentRow(0)
        self.retranslate()
        self.set_shortcuts(self.bindings)

    def _form(self, group):
        form = QFormLayout(group)
        form.setContentsMargins(16, 24, 16, 16)
        form.setSpacing(12)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        return form

    def _section(self, group):
        scroll = QScrollArea()
        scroll.setObjectName("settingsSectionScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("settingsSectionBody")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(group)
        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def _filter(self, query):
        terms = search_text(query).split()

        def matches(text):
            normalized = search_text(text)
            return all(term in normalized for term in terms)

        appearance = searchable_labels("Appearance", "Theme") + " " + " ".join(
            searchable_labels(title, description) for theme_id, title, description in THEME_CHOICES
        )
        language = searchable_labels("Language", "Interface language") + " Português English pt_BR en"
        all_shortcuts = matches(searchable_labels("Shortcuts", "Keyboard shortcuts"))
        visible_rows = []
        for name, commands in SHORTCUT_GROUPS.items():
            group_matches = []
            for action_id, title, default in commands:
                visible = all_shortcuts or matches(searchable_labels(name, title) + " " + self.bindings[action_id] + " " + default)
                self.shortcut_rows[action_id].setVisible(visible)
                group_matches.append(visible)
            self.shortcut_groups[name].setVisible(any(group_matches))
            visible_rows.extend(group_matches)
        visible_sections = (matches(appearance), matches(language), any(visible_rows))
        for index, visible in enumerate(visible_sections):
            self.navigation.item(index).setHidden(not visible)
        self.navigation.setVisible(any(visible_sections))
        if not any(visible_sections):
            self.sections.setCurrentWidget(self.no_results)
            return
        current = self.navigation.currentRow()
        if current < 0 or not visible_sections[current]:
            current = visible_sections.index(True)
            self.navigation.setCurrentRow(current)
        self.sections.setCurrentIndex(current)

    def _theme_selected(self):
        self._update_theme_description()
        self.theme_changed.emit(self.theme_combo.currentData())

    def _update_theme_description(self):
        description = next(description for theme_id, title, description in THEME_CHOICES
                           if theme_id == self.theme_combo.currentData())
        self.theme_description.setText(tr(description))

    def set_preferences(self, theme, language):
        with QSignalBlocker(self.theme_combo), QSignalBlocker(self.language_combo):
            self.theme_combo.setCurrentIndex(self.theme_combo.findData(theme))
            self.language_combo.setCurrentIndex(self.language_combo.findData(language))
        self._update_theme_description()

    def set_shortcuts(self, bindings):
        self.bindings = dict(bindings)
        for action_id, row in self.shortcut_rows.items():
            row.set_sequence(bindings[action_id])
            row.set_error()
        self.restore_all_button.setEnabled(bindings != DEFAULT_SHORTCUTS)
        self._filter(self.search.text())

    def set_shortcut_error(self, action_id, message, **values):
        self.shortcut_rows[action_id].set_sequence(self.bindings[action_id])
        self.shortcut_rows[action_id].set_error(message, **values)

    def set_save_status(self, successful):
        self.save_failed = not successful
        self.save_status.setText(tr(
            "Could not save your preferences. Check the settings folder permissions."
            if self.save_failed else "Changes are applied and saved automatically."
        ))

    def retranslate(self):
        self.title.setText(tr("Settings"))
        self.subtitle.setText(tr("Customize your workspace"))
        self.search.setPlaceholderText(tr("Search settings..."))
        self.search.setAccessibleName(tr("Search settings"))
        for index, title in enumerate(self.SECTION_TITLES):
            self.navigation.item(index).setText(tr(title))
        self.appearance_group.setTitle(tr("Appearance"))
        self.theme_label.setText(tr("Theme"))
        with QSignalBlocker(self.theme_combo):
            for index, (theme_id, title, description) in enumerate(THEME_CHOICES):
                self.theme_combo.setItemText(index, tr(title))
        self._update_theme_description()
        self.language_group.setTitle(tr("Language"))
        self.language_label.setText(tr("Interface language"))
        self.shortcuts_group.setTitle(tr("Keyboard shortcuts"))
        for name, group in self.shortcut_groups.items():
            group.setTitle(tr(name))
        self.shortcuts_hint.setText(tr("Click a field and press the new shortcut. Clear it to disable the command."))
        for row in self.shortcut_rows.values():
            row.retranslate()
        self.restore_all_button.setText(tr("Restore all defaults"))
        self.no_results.setText(tr("No settings found. Try another search."))
        self.back_button.setText(tr("Close"))
        self.set_save_status(not self.save_failed)
        self._filter(self.search.text())
