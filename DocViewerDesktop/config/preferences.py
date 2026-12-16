from PySide6.QtCore import QSettings


THEME_IDS = ("high_contrast", "neutral_light", "neutral_dark", "legacy")
LANGUAGE_IDS = ("pt_BR", "en")


class Preferences:
    def __init__(self, storage=None):
        self.storage = storage if storage is not None else QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, "DocViewer", "DocViewer"
        )
        theme = self.storage.value("appearance/theme", "high_contrast")
        language = self.storage.value("general/language", "pt_BR")
        self.theme = theme if theme in THEME_IDS else "high_contrast"
        self.language = language if language in LANGUAGE_IDS else "pt_BR"

    def save(self, theme, language):
        if theme not in THEME_IDS or language not in LANGUAGE_IDS:
            raise ValueError("Unsupported theme or language")
        self.theme = theme
        self.language = language
        self.storage.setValue("appearance/theme", theme)
        self.storage.setValue("general/language", language)
        self.storage.sync()
        return self.storage.status() == QSettings.Status.NoError
