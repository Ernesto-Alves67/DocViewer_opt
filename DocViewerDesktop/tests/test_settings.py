import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP))

from PySide6.QtCore import QEvent, QSettings, Qt
from PySide6.QtGui import QFont, QFontDatabase, QWindow
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox, QTabBar, QToolButton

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
        dialog = self.window.ui.settings_dialog
        self.assertIs(self.app.activeModalWidget(), dialog)
        self.assertIs(dialog.parentWidget(), self.window)
        self.assertTrue(self.window.ui.buttons_frame.isVisible())
        self.assertEqual(tabs.count(), 1)
        QTest.mouseClick(self.window.ui.settings_page.back_button, Qt.MouseButton.LeftButton)
        self.assertFalse(dialog.isVisible())
        self.assertIs(tabs.currentWidget(), original_tab)
        self.window.show_settings()
        dialog.reject()
        self.assertIsNone(self.app.activeModalWidget())
        self.assertTrue(self.window.shortcut_manager.enabled)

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

    def test_gear_and_dialog_icons(self):
        ui = self.window.ui
        self.assertEqual(ui.settings_btn.text(), "")
        self.assertFalse(ui.settings_btn.icon().isNull())
        self.assertLess(ui.settings_btn.geometry().right(), ui.minimize_btn.geometry().left())
        self.assertFalse(self.window.windowIcon().isNull())
        for dialog in (ui.settings_dialog, QMessageBox(self.window), QInputDialog(self.window), QFileDialog(self.window)):
            self.assertEqual(dialog.windowIcon().cacheKey(), self.window.windowIcon().cacheKey())

    def test_all_resize_grips_follow_window_state_and_cursor_direction(self):
        window = self.window
        w, h = window.width() - 1, window.height() - 1
        for x, y, edge, cursor in (
            (0, 0, Qt.TopEdge | Qt.LeftEdge, Qt.SizeFDiagCursor),
            (w, 0, Qt.TopEdge | Qt.RightEdge, Qt.SizeBDiagCursor),
            (0, h, Qt.BottomEdge | Qt.LeftEdge, Qt.SizeBDiagCursor),
            (w, h, Qt.BottomEdge | Qt.RightEdge, Qt.SizeFDiagCursor),
            (0, h//2, Qt.LeftEdge, Qt.SizeHorCursor), (w, h//2, Qt.RightEdge, Qt.SizeHorCursor),
            (w//2, 0, Qt.TopEdge, Qt.SizeVerCursor), (w//2, h, Qt.BottomEdge, Qt.SizeVerCursor),
        ):
            grip = window.childAt(x, y)
            self.assertEqual(grip.edges, edge)
            self.assertEqual(grip.cursor().shape(), cursor)
            with patch.object(QWindow, "startSystemResize", return_value=True) as resize:
                QTest.mouseClick(grip, Qt.LeftButton)
                resize.assert_called_once_with(edge)
        window.showMaximized()
        self.app.processEvents()
        self.assertTrue(all(grip.isHidden() for grip in window.resize_grips.values()))
        window.showNormal()
        self.app.processEvents()
        self.assertIs(window.childAt(1, 1), window.resize_grips[Qt.TopEdge | Qt.LeftEdge])

    def test_close_button_keeps_clickable_inset_after_adding_switching_and_restyling_tabs(self):
        tabs = self.window.ui.tab_widget
        bar = tabs.tabBar()

        def button_and_gap(index):
            slot = bar.tabButton(index, QTabBar.ButtonPosition.RightSide)
            button = slot.findChild(QToolButton)
            corner = button.mapTo(bar, button.rect().topRight())
            self.assertFalse(button.icon().isNull())
            return button, bar.tabRect(index).right() - corner.x()

        initial = button_and_gap(0)[1]
        self.assertGreaterEqual(initial, 8)
        for i in range(6):
            self.window.new_file()
        self.window.set_theme("neutral_light")
        tabs.setTabText(3, "Nome longo do documento.md")
        tabs.setCurrentIndex(3)
        self.app.processEvents()
        for i in range(tabs.count()):
            self.assertEqual(button_and_gap(i)[1], initial)
        original = tabs.widget(3)
        QTest.mouseClick(button_and_gap(3)[0], Qt.LeftButton)
        self.assertEqual(tabs.count(), 6)
        self.assertEqual(tabs.indexOf(original), -1)

    def test_preview_links_and_surrounding_text_contrast_across_themes(self):
        self.editor.setPlainText("Texto antes do [link legível](https://example.org) e depois.")

        def luminance(color):
            channels = (color.redF(), color.greenF(), color.blueF())
            return sum(weight * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
                       for v, weight in zip(channels, (.2126, .7152, .0722)))

        preview = self.window.ui.previewArea2
        for theme in PALETTES:
            self.window.set_theme(theme)
            self.app.processEvents()
            image = preview.viewport().grab().toImage()
            background = luminance(image.pixelColor(image.width() - 20, image.height() - 20))
            for word in ("Texto", "link legível", "depois"):
                fmt = preview.document().find(word).charFormat()
                self.assertEqual(fmt.isAnchor(), word == "link legível")
                if fmt.isAnchor():
                    self.assertTrue(fmt.fontUnderline())
                fg = luminance(fmt.foreground().color())
                self.assertGreaterEqual((max(background, fg) + .05) / (min(background, fg) + .05), 4.5, (theme, word))

    def test_sync_scroll_both_directions_across_renders_and_tabs_and_restart(self):
        window = self.window
        self.editor.setPlainText("\n\n".join(f"## Heading {i}" for i in range(150)))
        self.app.processEvents()
        source = self.editor.verticalScrollBar()
        preview = window.ui.previewArea2.verticalScrollBar()
        self.assertGreater(source.maximum(), 0)
        self.assertGreater(preview.maximum(), 0)
        source.setValue(source.maximum() // 2)
        self.assertAlmostEqual(preview.value() / preview.maximum(), .5, places=2)
        preview.setValue(preview.maximum())
        self.assertEqual(source.value(), source.maximum())
        window.ui.sync_scroll.click()
        preview.setValue(42)
        source.setValue(0)
        window.updateAfterTabChange(self.editor)
        self.assertEqual(preview.value(), 42)
        self.assertFalse(self.preferences().sync_scroll)
        self.assertFalse(self.new_window().ui.sync_scroll.isChecked())
        window.ui.sync_scroll.click()
        self.assertEqual(preview.value(), 0)
        window.new_file()
        self.app.processEvents()
        source.setValue(source.maximum())
        self.assertEqual(preview.value(), 0)
        window.ui.tab_widget.setCurrentIndex(0)
        self.app.processEvents()
        self.assertEqual(preview.value(), preview.maximum())

    def test_recent_files_persist_reorder_and_reopen_only_successful_reads(self):
        self.window.ui.menu.aboutToShow.emit()
        self.assertFalse(self.window.recent_separator.isVisible())
        self.assertFalse(self.window.recent_menu.menuAction().isVisible())
        paths = [Path(self.directory.name, f"Arquivo & {index}.md") for index in range(12)]
        for path in paths:
            path.write_text(path.name, encoding="utf-8")
            self.window.open_initial_File(str(path))
        self.window.open_initial_File(str(paths[5]))
        expected = [str(paths[5])] + [str(p) for p in reversed(paths[2:]) if p != paths[5]]
        restarted = self.new_window()
        restarted.populate_recent_files()
        actions = restarted.recent_menu.actions()
        self.assertTrue(restarted.recent_separator.isVisible())
        self.assertTrue(restarted.recent_menu.menuAction().isVisible())
        self.assertEqual(len(actions), 10)
        self.assertEqual(restarted.preferences.recent_files(), expected)
        actions[-1].trigger()
        self.assertEqual(restarted.ui.editArea.toPlainText(), paths[2].name)
        self.assertEqual(self.preferences().recent_files()[0], str(paths[2]))
        paths[2].unlink()
        with patch("editor.actions.edit_actions.QMessageBox.warning") as warning:
            actions[-1].trigger()
            warning.assert_called_once()
        self.assertEqual(restarted.ui.tab_widget.count(), 2)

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
        self.assertEqual(self.window.ui.settings_btn.accessibleName(), "Settings")
        self.assertEqual(self.window.ui.bold_btn.toolTip(), "Bold")
        bar = self.window.ui.tab_widget.tabBar()
        close_button = bar.tabButton(0, QTabBar.ButtonPosition.RightSide)
        self.assertEqual(close_button.toolTip(), "Close tab")
        self.assertEqual([action.text() for action in self.window.ui.menu.actions()],
                         ["New file", "Open file", "Save file", "", "Recent files"])
        self.assertEqual(self.window.ui.tab_widget.tabText(0), "New File (1)*")
        self.assertEqual(self.preferences().language, "en")
        self.assertEqual(self.document_state(), before)
        combo.setCurrentIndex(combo.findData("pt_BR"))
        self.assertEqual(self.window.ui.file_btn.text(), "Arquivo")
        self.assertEqual(self.window.ui.settings_btn.toolTip(), "Configurações")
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
        changed = self.window.theme_manager.preview_html(original)
        self.assertIn("background: #161b22", changed)
        self.assertIn("text-decoration: underline", changed)
        self.assertTrue(changed.endswith("<code>#161b22</code>"))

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
