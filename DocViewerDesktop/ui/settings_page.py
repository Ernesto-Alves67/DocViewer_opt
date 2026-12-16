from PySide6.QtCore import QSignalBlocker, Signal, Qt
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QGroupBox, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from config.translations import tr
from ui.themes import THEME_CHOICES


class SettingsPage(QWidget):
    theme_changed = Signal(str)
    language_changed = Signal(str)
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        self.title = QLabel()
        self.title.setObjectName("settingsTitle")
        self.subtitle = QLabel()
        self.subtitle.setObjectName("settingsSubtitle")
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)

        self.appearance_group = QGroupBox()
        appearance = QFormLayout(self.appearance_group)
        appearance.setContentsMargins(18, 24, 18, 18)
        appearance.setSpacing(14)
        self.theme_label = QLabel()
        self.theme_combo = QComboBox()
        self.theme_combo.setMinimumSize(260, 36)
        for theme_id, title, description in THEME_CHOICES:
            self.theme_combo.addItem(tr(title), theme_id)
        self.theme_description = QLabel()
        self.theme_description.setWordWrap(True)
        appearance.addRow(self.theme_label, self.theme_combo)
        appearance.addRow(self.theme_description)
        layout.addWidget(self.appearance_group)

        self.language_group = QGroupBox()
        language = QFormLayout(self.language_group)
        language.setContentsMargins(18, 24, 18, 18)
        language.setSpacing(14)
        self.language_label = QLabel()
        self.language_combo = QComboBox()
        self.language_combo.setMinimumSize(260, 36)
        self.language_combo.addItem("Português", "pt_BR")
        self.language_combo.addItem("English", "en")
        language.addRow(self.language_label, self.language_combo)
        layout.addWidget(self.language_group)

        self.save_status = QLabel()
        self.save_status.setWordWrap(True)
        self.save_failed = False
        layout.addWidget(self.save_status)
        self.back_button = QPushButton()
        self.back_button.setObjectName("backToEditor")
        self.back_button.setMinimumHeight(36)
        self.back_button.setMaximumWidth(180)
        self.back_button.clicked.connect(self.back_requested.emit)
        layout.addWidget(self.back_button)
        layout.addStretch()

        self.theme_combo.currentIndexChanged.connect(self._theme_selected)
        self.language_combo.currentIndexChanged.connect(
            lambda: self.language_changed.emit(self.language_combo.currentData())
        )
        self.retranslate()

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

    def set_save_status(self, successful):
        self.save_failed = not successful
        self.save_status.setText(tr(
            "Could not save your preferences. Check the settings folder permissions."
            if self.save_failed else "Changes are applied and saved automatically."
        ))

    def retranslate(self):
        self.title.setText(tr("Settings"))
        self.subtitle.setText(tr("Customize your workspace"))
        self.appearance_group.setTitle(tr("Appearance"))
        self.theme_label.setText(tr("Theme"))
        with QSignalBlocker(self.theme_combo):
            for index, (theme_id, title, description) in enumerate(THEME_CHOICES):
                self.theme_combo.setItemText(index, tr(title))
        self._update_theme_description()
        self.language_group.setTitle(tr("Language"))
        self.language_label.setText(tr("Interface language"))
        self.back_button.setText(tr("Back to editor"))
        self.set_save_status(not self.save_failed)
