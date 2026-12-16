import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP))

from PySide6.QtCore import QEvent, QSettings, Qt, QTimer
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QTabBar

from config.preferences import Preferences
from config.translations import LanguageManager, tr
from editor.editor_core import MarkdownEditor
from ui.themes import LEGACY_PREVIEW, PALETTES


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="docviewer preferences ")
        self.addCleanup(self.directory.cleanup)
        self.filename = str(Path(self.directory.name) / "settings.ini")

    def preferences(self):
        return Preferences(QSettings(self.filename, QSettings.Format.IniFormat))

    def test_defaults_preserve_original_theme_and_portuguese(self):
        preferences = self.preferences()
        self.assertEqual((preferences.theme, preferences.language), ("high_contrast", "pt_BR"))

    def test_preferences_are_restored_from_another_instance(self):
        self.assertTrue(self.preferences().save("neutral_light", "en"))
        restored = self.preferences()
        self.assertEqual((restored.theme, restored.language), ("neutral_light", "en"))

    def test_legacy_theme_is_saved_and_restored(self):
        self.assertTrue(self.preferences().save("legacy", "pt_BR"))
        self.assertEqual(self.preferences().theme, "legacy")

    def test_invalid_stored_values_fall_back_to_supported_defaults(self):
        storage = QSettings(self.filename, QSettings.Format.IniFormat)
        storage.setValue("appearance/theme", "removed-theme")
        storage.setValue("general/language", "es")
        storage.sync()
        preferences = self.preferences()
        self.assertEqual((preferences.theme, preferences.language), ("high_contrast", "pt_BR"))
        with self.assertRaises(ValueError):
            preferences.save("high_contrast", "es")


class SettingsIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.original_font = cls.app.font()
        cls.original_palette = cls.app.palette()
        cls.original_stylesheet = cls.app.styleSheet()
        font_file = Path("C:/Windows/Fonts/arial.ttf")
        if font_file.exists():
            font_id = QFontDatabase.addApplicationFont(str(font_file))
            cls.app.setFont(QFont(QFontDatabase.applicationFontFamilies(font_id)[0], 10))

    @classmethod
    def tearDownClass(cls):
        LanguageManager().set_language("pt_BR")
        cls.app.setStyleSheet(cls.original_stylesheet)
        cls.app.setPalette(cls.original_palette)
        cls.app.setFont(cls.original_font)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="docviewer settings test ")
        self.filename = str(Path(self.directory.name) / "settings.ini")
        self.windows = []
        self.window = self.new_window()
        self.editor = self.window.ui.editArea

    def tearDown(self):
        for window in self.windows:
            window.hide()
            window.deleteLater()
        self.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        LanguageManager().set_language("pt_BR")
        self.directory.cleanup()

    def preferences(self):
        return Preferences(QSettings(self.filename, QSettings.Format.IniFormat))

    def new_window(self):
        with patch("editor.editor_core.Preferences", side_effect=self.preferences), patch("builtins.print"):
            window = MarkdownEditor()
        self.windows.append(window)
        window.show()
        self.app.processEvents()
        return window

    def document_state(self):
        return (self.editor.toPlainText(), self.editor.textCursor().position(),
                self.editor.document().isModified(),
                tuple(info[1] for info in self.window.ui.open_files.values()))

    def test_settings_navigation_preserves_documents_and_file_menu(self):
        tabs = self.window.ui.tab_widget
        original_tab = tabs.currentWidget()
        QTest.mouseClick(self.window.ui.settings_btn, Qt.MouseButton.LeftButton)
        self.assertIs(self.window.ui.content_stack.currentWidget(), self.window.ui.settings_page)
        self.assertFalse(self.window.ui.buttons_frame.isVisible())
        self.assertEqual(tabs.count(), 1)
        QTest.mouseClick(self.window.ui.settings_page.back_button, Qt.MouseButton.LeftButton)
        self.assertIs(self.window.ui.content_stack.currentWidget(), self.window.ui.splitter)
        self.assertIs(tabs.currentWidget(), original_tab)
        self.window.show_settings()
        QTimer.singleShot(0, self.window.ui.menu.close)
        QTest.mouseClick(self.window.ui.file_btn, Qt.MouseButton.LeftButton)
        self.assertFalse(self.window.ui.settings_btn.isChecked())
        self.assertIs(self.window.ui.content_stack.currentWidget(), self.window.ui.splitter)

    def test_theme_choices_update_editor_preview_and_persist_without_editing_document(self):
        self.editor.insertPlainText("# Documento\n\nConteúdo #161b22 preservado.")
        self.editor.moveCursor(self.editor.textCursor().MoveOperation.Start)
        before = self.document_state()
        combo = self.window.ui.settings_page.theme_combo
        for theme_id in ("neutral_light", "neutral_dark", "legacy", "high_contrast"):
            with self.subTest(theme=theme_id):
                combo.setCurrentIndex(combo.findData(theme_id))
                self.app.processEvents()
                self.assertEqual(self.document_state(), before)
                self.assertEqual(self.preferences().theme, theme_id)
                self.assertIn("Conteúdo #161b22 preservado.", self.window.ui.previewArea2.toPlainText())
                preview = self.window.ui.previewArea2.viewport().grab().toImage()
                color = preview.pixelColor(preview.width() - 20, preview.height() - 20).name()
                expected = "#161b22" if theme_id in ("high_contrast", "legacy") else PALETTES[theme_id]["surface"]
                self.assertEqual(color, expected)

    def test_legacy_has_light_editor_dark_preview_and_readable_underlined_links(self):
        self.editor.insertPlainText("[nome_link](https://example.com)\n\n## O amanhã depois do agora\n\n- [x] que o amanhã")
        before = self.document_state()
        combo = self.window.ui.settings_page.theme_combo
        index = combo.findData("legacy")
        self.assertGreaterEqual(index, 0)
        self.assertEqual(combo.itemText(index), "Legacy")
        combo.setCurrentIndex(index)
        self.app.processEvents()
        self.assertEqual(self.document_state(), before)
        image = self.editor.viewport().grab().toImage()
        self.assertEqual(image.pixelColor(image.width() - 20, image.height() - 20).name(), "#dcdcdc")
        preview = self.window.ui.previewArea2
        image = preview.viewport().grab().toImage()
        background = image.pixelColor(image.width() - 20, image.height() - 20)
        self.assertEqual(background.name(), "#161b22")
        link = preview.document().find("nome_link").charFormat()
        self.assertTrue(link.isAnchor())
        self.assertTrue(link.fontUnderline())
        self.assertEqual(link.foreground().color().name(), LEGACY_PREVIEW["link"])

        def luminance(color):
            channels = (color.redF(), color.greenF(), color.blueF())
            linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                      for value in channels]
            return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

        contrast = (luminance(link.foreground().color()) + 0.05) / (luminance(background) + 0.05)
        self.assertGreaterEqual(contrast, 7)
        self.window.show_settings()
        self.app.processEvents()
        page = self.window.ui.settings_page.grab().toImage()
        self.assertEqual(page.pixelColor(page.width() - 20, page.height() - 20).name(), "#dcdcdc")
        self.window.set_language("en")
        self.assertEqual(combo.itemText(combo.findData("legacy")), "Legacy")
        restarted = self.new_window()
        self.assertEqual(restarted.theme_manager.theme_id, "legacy")
        self.assertEqual(restarted.ui.settings_page.theme_combo.currentData(), "legacy")

    def test_language_changes_update_labels_menus_tooltips_and_new_tabs(self):
        self.editor.insertPlainText("Texto em português que não deve ser traduzido.")
        before = self.document_state()
        combo = self.window.ui.settings_page.language_combo
        combo.setCurrentIndex(combo.findData("en"))
        self.assertEqual(self.window.ui.file_btn.text(), "File")
        self.assertEqual(self.window.ui.settings_btn.text(), "Settings")
        self.assertEqual(self.window.ui.bold_btn.toolTip(), "Bold")
        bar = self.window.ui.tab_widget.tabBar()
        close_button = bar.tabButton(0, QTabBar.ButtonPosition.RightSide)
        self.assertEqual(close_button.toolTip(), "Close tab")
        self.assertEqual([action.text() for action in self.window.ui.menu.actions()],
                         ["New file", "Open file", "Save file"])
        self.assertEqual(self.window.ui.tab_widget.tabText(0), "New File (1)*")
        self.assertEqual(self.preferences().language, "en")
        self.assertEqual(self.document_state(), before)
        combo.setCurrentIndex(combo.findData("pt_BR"))
        self.assertEqual(self.window.ui.file_btn.text(), "Arquivo")
        self.assertEqual(self.window.ui.settings_btn.text(), "Configurações")
        self.assertEqual(self.window.ui.bold_btn.toolTip(), "Negrito")
        self.assertEqual(close_button.toolTip(), "Fechar aba")
        self.assertEqual(self.window.ui.tab_widget.tabText(0), "Novo Arquivo (1)*")
        self.assertEqual(self.document_state(), before)

    def test_language_change_does_not_rename_saved_or_custom_named_documents(self):
        tab = self.window.ui.tab_widget.currentWidget()
        self.window.ui.open_files[tab] = ["C:/docs/Notas.md", False, False]
        self.window.ui.tab_widget.setTabText(0, "Notas.md")
        self.window.set_language("en")
        self.assertEqual(self.window.ui.open_files[tab][0], "C:/docs/Notas.md")
        self.assertEqual(self.window.ui.tab_widget.tabText(0), "Notas.md")
        self.window.ui.open_files[tab] = ["Meu documento", False, True]
        self.window.ui.tab_widget.setTabText(0, "Meu documento")
        self.window.set_language("pt_BR")
        self.assertEqual(self.window.ui.tab_widget.tabText(0), "Meu documento")

    def test_restart_and_new_documents_use_saved_theme_and_language(self):
        self.window.set_theme("neutral_light")
        self.window.set_language("en")
        restarted = self.new_window()
        self.assertEqual(restarted.theme_manager.theme_id, "neutral_light")
        self.assertEqual(restarted.language_manager.language, "en")
        self.assertEqual(restarted.ui.settings_page.theme_combo.currentData(), "neutral_light")
        self.assertEqual(restarted.ui.file_btn.text(), "File")
        restarted.new_file()
        self.app.processEvents()
        self.assertEqual(restarted.ui.tab_widget.tabText(1), "New File (2)")
        editor = restarted.ui.editArea.viewport().grab().toImage()
        self.assertEqual(editor.pixelColor(20, 20).name(), PALETTES["neutral_light"]["surface"])

    def test_standard_confirmation_buttons_follow_selected_language(self):
        for language, expected in (("pt_BR", "Sim"), ("en", "Yes")):
            with self.subTest(language=language):
                self.window.set_language(language)
                box = QMessageBox(QMessageBox.Icon.Question, "DocViewer", "?",
                                  QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
                self.assertEqual(box.button(QMessageBox.StandardButton.Yes).text().replace("&", ""), expected)
                box.deleteLater()

    def test_preview_theme_only_changes_css_and_restores_original_styles(self):
        original = '<style>body { color: #E6edf3; background: #161b22; }</style><code>#161b22</code>'
        self.window.set_theme("neutral_light")
        changed = self.window.theme_manager.preview_html(original)
        self.assertIn('<code>#161b22</code>', changed)
        self.assertIn('background: #ffffff', changed)
        self.window.set_theme("high_contrast")
        self.assertEqual(self.window.theme_manager.preview_html(original), original)

    def test_save_failure_is_visible_and_does_not_revert_current_choices(self):
        with patch.object(self.window.preferences, "save", return_value=False):
            self.window.set_theme("neutral_dark")
            self.assertTrue(self.window.ui.settings_page.save_failed)
            self.assertIn("Não foi possível salvar", self.window.ui.settings_page.save_status.text())
            self.window.set_language("en")
            self.assertIn("Could not save", self.window.ui.settings_page.save_status.text())
            self.assertEqual(self.window.ui.settings_page.theme_combo.currentData(), "neutral_dark")
            self.assertEqual(self.window.ui.settings_page.language_combo.currentData(), "en")


if __name__ == "__main__":
    unittest.main()
