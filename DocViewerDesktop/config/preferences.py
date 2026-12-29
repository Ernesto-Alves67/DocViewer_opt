import os

from PySide6.QtCore import QSettings
from config.shortcuts import DEFAULT_SHORTCUTS, EDITOR_SHORTCUTS, normalize_bindings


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
        self.sync_scroll = self.storage.value("editor/syncScroll", True, type=bool)
        stored_shortcuts = {key: self.storage.value("shortcuts/" + key) for key in DEFAULT_SHORTCUTS
                            if self.storage.contains("shortcuts/" + key)}
        # Preserve existing custom assignments when a new command introduces a default.
        for key, title, default in EDITOR_SHORTCUTS:
            if key not in stored_shortcuts:
                stored_shortcuts[key] = "" if default in stored_shortcuts.values() else default
        try:
            self.shortcuts = normalize_bindings(stored_shortcuts)
        except ValueError:
            self.shortcuts = dict(DEFAULT_SHORTCUTS)

    def set_scroll_sync(self, enabled):
        self.sync_scroll = enabled
        self.storage.setValue("editor/syncScroll", enabled)
        self.storage.sync()

    def recent_files(self):
        return self.storage.value("files/recent", [], type=list)[:10]

    def remember_file(self, path):
        path = os.path.abspath(path)
        others = [item for item in self.recent_files() if os.path.normcase(item) != os.path.normcase(path)]
        self.storage.setValue("files/recent", [path, *others[:9]])
        self.storage.sync()

    def save(self, theme, language, shortcuts=None):
        if theme not in THEME_IDS or language not in LANGUAGE_IDS:
            raise ValueError("Unsupported theme or language")
        shortcuts = normalize_bindings(self.shortcuts if shortcuts is None else shortcuts)
        self.theme = theme
        self.language = language
        self.shortcuts = shortcuts
        self.storage.setValue("appearance/theme", theme)
        self.storage.setValue("general/language", language)
        for action_id, keys in shortcuts.items():
            self.storage.setValue("shortcuts/" + action_id, keys)
        self.storage.sync()
        return self.storage.status() == QSettings.Status.NoError
