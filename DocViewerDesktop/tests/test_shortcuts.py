import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QEvent, QSettings, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QToolButton

from config.preferences import Preferences
from config.shortcuts import DEFAULT_SHORTCUTS, ShortcutConflict, normalize_shortcut, validate_shortcut
from config.translations import LanguageManager
from editor.editor_core import MarkdownEditor


class ShortcutPreferencesTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="docviewer shortcuts ")
        self.addCleanup(self.directory.cleanup)
        self.filename = str(Path(self.directory.name) / "settings.ini")

    def preferences(self):
        return Preferences(QSettings(self.filename, QSettings.Format.IniFormat))

    def test_default_interface_and_editor_commands(self):
        self.assertEqual(self.preferences().shortcuts, {
            "new_file": "Ctrl+N", "open_file": "Ctrl+O", "save_file": "Ctrl+S",
            "refresh_preview": "Ctrl+R", "swap_panels": "Ctrl+\\", "toggle_orientation": "Ctrl+Q",
            "duplicate_lines": "Ctrl+D", "delete_lines": "Ctrl+Shift+K", "bold": "Ctrl+B",
            "italic": "Ctrl+I", "code_block": "Ctrl+Alt+C",
        })

    def test_single_combinations_function_keys_and_disabled_commands(self):
        self.assertEqual(normalize_shortcut("ctrl+shift+n"), "Ctrl+Shift+N")
        self.assertEqual(normalize_shortcut("F2"), "F2")
        self.assertEqual(normalize_shortcut(""), "")
        for keys in ("N", "Shift+N", "Ctrl+K, Ctrl+C", "Ctrl+NoSuchKey"):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                normalize_shortcut(keys)
        with self.assertRaises(ShortcutConflict) as context:
            validate_shortcut("new_file", "Ctrl+S", DEFAULT_SHORTCUTS)
        self.assertEqual(context.exception.action_id, "save_file")

    def test_swapped_and_disabled_bindings_survive_reload_and_theme_updates(self):
        bindings = dict(DEFAULT_SHORTCUTS, new_file="Ctrl+O", open_file="Ctrl+N", refresh_preview="")
        preferences = self.preferences()
        self.assertTrue(preferences.save("legacy", "en", bindings))
        preferences = self.preferences()
        self.assertEqual(preferences.shortcuts, bindings)
        preferences.save("neutral_light", "pt_BR")
        self.assertEqual(self.preferences().shortcuts, bindings)

    def test_invalid_or_conflicting_stored_bindings_restore_consistent_defaults(self):
        for value in ("Ctrl+S", "invalid"):
            with self.subTest(value=value):
                storage = QSettings(self.filename, QSettings.Format.IniFormat)
                storage.setValue("shortcuts/new_file", value)
                storage.sync()
                self.assertEqual(self.preferences().shortcuts, DEFAULT_SHORTCUTS)

    def test_existing_custom_shortcut_takes_precedence_over_new_editor_default(self):
        storage = QSettings(self.filename, QSettings.Format.IniFormat)
        storage.setValue("shortcuts/new_file", "Ctrl+D")
        storage.sync()
        self.assertEqual(self.preferences().shortcuts["new_file"], "Ctrl+D")
        self.assertEqual(self.preferences().shortcuts["duplicate_lines"], "")


class ShortcutIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.original_stylesheet = cls.app.styleSheet()
        cls.original_palette = cls.app.palette()

    @classmethod
    def tearDownClass(cls):
        cls.app.setStyleSheet(cls.original_stylesheet)
        cls.app.setPalette(cls.original_palette)
        LanguageManager().set_language("pt_BR")

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="docviewer shortcuts ui ")
        self.filename = str(Path(self.directory.name) / "settings.ini")
        self.windows = []
        self.window = self.new_window()
        self.page = self.window.ui.settings_page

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
        window.activateWindow()
        self.app.processEvents()
        return window

    def press(self, key, modifiers=Qt.KeyboardModifier.ControlModifier, window=None):
        window = window or self.window
        self.app.processEvents()
        window.ui.editArea.setFocus()
        QTest.keyClick(window.ui.editArea, key, modifiers)
        self.app.processEvents()

    def show_shortcuts(self):
        self.window.show_settings()
        self.page.search.clear()
        self.page.navigation.setCurrentRow(2)
        self.app.processEvents()

    def click(self, widget):
        self.page.sections.currentWidget().ensureWidgetVisible(widget)
        self.app.processEvents()
        QTest.mouseClick(widget, Qt.MouseButton.LeftButton)
        self.app.processEvents()

    def test_navigation_and_search_display_one_section_with_accent_insensitive_matching(self):
        self.window.show_settings()
        self.assertTrue(self.page.appearance_group.isVisible())
        self.assertFalse(self.page.language_group.isVisible())
        self.assertFalse(self.page.shortcuts_group.isVisible())
        self.page.navigation.setCurrentRow(1)
        self.assertFalse(self.page.appearance_group.isVisible())
        self.assertTrue(self.page.language_group.isVisible())
        self.page.search.setText("APARENCIA")
        self.assertEqual(self.page.sections.currentIndex(), 0)
        self.page.search.setText("Ctrl+S")
        self.assertEqual(self.page.sections.currentIndex(), 2)
        self.assertFalse(self.page.shortcut_rows["save_file"].isHidden())
        self.assertTrue(self.page.shortcut_rows["new_file"].isHidden())
        self.page.search.setText("no-such-setting")
        self.assertIs(self.page.sections.currentWidget(), self.page.no_results)
        self.assertTrue(self.page.navigation.isHidden())
        self.page.search.clear()
        self.assertFalse(self.page.navigation.isHidden())
        self.assertTrue(all(not row.isHidden() for row in self.page.shortcut_rows.values()))
        self.window.set_language("en")
        self.page.search.setText("idioma")
        self.assertEqual(self.page.sections.currentIndex(), 1)
        self.assertEqual(self.page.search.placeholderText(), "Search settings...")

    def test_remapped_shortcut_replaces_old_keys_and_fires_once(self):
        action = self.window.shortcut_manager.actions["new_file"]
        triggered = QSignalSpy(action.triggered)
        self.press(Qt.Key.Key_N)
        self.assertEqual(self.window.ui.tab_widget.count(), 2)
        self.assertEqual(triggered.count(), 1)
        self.window.set_shortcut("new_file", "Ctrl+Shift+N")
        self.assertEqual(self.window.ui.menu.actions()[0].shortcut().toString(), "Ctrl+Shift+N")
        self.press(Qt.Key.Key_N)
        self.assertEqual(self.window.ui.tab_widget.count(), 2)
        self.press(Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(self.window.ui.tab_widget.count(), 3)
        self.assertEqual(triggered.count(), 2)

    def test_real_key_capture_does_not_trigger_editor_commands_and_persists(self):
        self.show_shortcuts()
        row = self.page.shortcut_rows["new_file"]
        save_triggered = QSignalSpy(self.window.shortcut_manager.actions["save_file"].triggered)
        row.key_edit.setFocus()
        QTest.keyClick(row.key_edit, Qt.Key.Key_J,
                       Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        QTest.qWait(1100)
        self.assertEqual(self.preferences().shortcuts["new_file"], "Ctrl+Shift+J")
        self.assertEqual(self.window.ui.tab_widget.count(), 1)
        QTest.keyClick(row.key_edit, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
        QTest.qWait(1100)
        self.assertEqual(save_triggered.count(), 0)
        self.assertEqual(self.preferences().shortcuts["new_file"], "Ctrl+Shift+J")
        self.assertFalse(row.error.isHidden())
        self.window.show_editor()
        self.press(Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(self.window.ui.tab_widget.count(), 2)

    def test_restore_individual_all_and_disabled_shortcut(self):
        self.window.set_shortcut("new_file", "")
        self.press(Qt.Key.Key_N)
        self.assertEqual(self.window.ui.tab_widget.count(), 1)
        self.show_shortcuts()
        self.click(self.page.shortcut_rows["new_file"].restore_button)
        self.assertEqual(self.preferences().shortcuts["new_file"], "Ctrl+N")
        self.window.set_shortcut("new_file", "Ctrl+Shift+N")
        self.window.set_shortcut("save_file", "Ctrl+Shift+S")
        self.click(self.page.restore_all_button)
        self.assertEqual(self.preferences().shortcuts, DEFAULT_SHORTCUTS)
        self.assertFalse(self.page.restore_all_button.isEnabled())
        self.window.show_editor()
        self.press(Qt.Key.Key_N)
        self.assertEqual(self.window.ui.tab_widget.count(), 2)

    def test_editor_group_search_and_clear_button(self):
        self.show_shortcuts()
        self.page.search.setText("editor de texto duplicar")
        self.assertTrue(self.page.shortcut_groups["Text editor"].isVisible())
        self.assertFalse(self.page.shortcut_groups["Interface"].isVisible())
        row = self.page.shortcut_rows["duplicate_lines"]
        self.assertTrue(row.isVisible())
        clear = row.key_edit.findChild(QToolButton)
        QTest.mouseClick(clear, Qt.LeftButton)
        self.assertEqual(self.preferences().shortcuts["duplicate_lines"], "")

    def test_line_edits_preserve_unicode_selection_boundaries_and_undo(self):
        editor = self.window.ui.editArea
        original = "um🙂\ndois\nfim"
        editor.setPlainText(original)
        cursor = editor.textCursor()
        cursor.setPosition(1)
        cursor.setPosition(editor.document().findBlockByNumber(2).position(), cursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        self.press(Qt.Key_D)
        self.assertEqual(editor.toPlainText(), "um🙂\ndois\num🙂\ndois\nfim")
        editor.undo()
        self.assertEqual(editor.toPlainText(), original)
        editor.moveCursor(cursor.MoveOperation.End)
        self.press(Qt.Key_K, Qt.ControlModifier | Qt.ShiftModifier)
        self.assertEqual(editor.toPlainText(), "um🙂\ndois")
        editor.undo()
        self.assertEqual(editor.toPlainText(), original)

    def test_code_block_button_inserts_fence_or_wraps_selection_in_one_undo_step(self):
        editor = self.window.ui.editArea
        self.window.ui.code_btn.click()
        self.assertEqual(editor.toPlainText(), "```\n\n```")
        self.assertEqual(editor.textCursor().position(), 4)
        editor.insertPlainText("example")
        self.assertIn("example", self.window.ui.previewArea2.toPlainText())
        original = "a = '```'\n[x]"
        editor.setPlainText(original)
        editor.selectAll()
        self.press(Qt.Key_C, Qt.ControlModifier | Qt.AltModifier)
        self.assertEqual(editor.toPlainText(), "````\n" + original + "\n````")
        self.assertIn("[x]", self.window.ui.previewArea2.toPlainText())
        editor.undo()
        self.assertEqual(editor.toPlainText(), original)

    def test_conflicts_and_invalid_keys_leave_active_bindings_unchanged(self):
        self.show_shortcuts()
        self.window.set_shortcut("new_file", "Ctrl+S")
        self.assertEqual(self.preferences().shortcuts, DEFAULT_SHORTCUTS)
        error = self.page.shortcut_rows["new_file"].error
        self.assertIn("Salvar Arquivo", error.text())
        self.window.set_language("en")
        self.assertIn("Save file", error.text())
        self.window.set_shortcut("new_file", "N")
        self.assertIn("Ctrl, Alt", error.text())
        self.window.set_shortcut("save_file", "Ctrl+Shift+S")
        self.window.set_shortcut("new_file", "Ctrl+S")
        self.window.restore_shortcut("save_file")
        self.assertEqual(self.preferences().shortcuts["save_file"], "Ctrl+Shift+S")
        self.assertIn("New file", self.page.shortcut_rows["save_file"].error.text())
        self.window.restore_shortcuts()
        self.assertEqual(self.preferences().shortcuts, DEFAULT_SHORTCUTS)

    def test_file_preview_and_panel_commands_use_the_default_keys_once(self):
        with patch("editor.actions.file_actions.QFileDialog.getOpenFileName", return_value=("", "")) as dialog:
            self.press(Qt.Key.Key_O)
            dialog.assert_called_once()
        with patch("editor.actions.file_actions.QFileDialog.getSaveFileName", return_value=("", "")) as dialog:
            self.press(Qt.Key.Key_S)
            dialog.assert_called_once()
        alignment = self.window.ui.editArea.alignment()
        with patch.object(self.window, "updateAfterTabChange") as refresh:
            self.press(Qt.Key.Key_R)
            refresh.assert_called_once_with(self.window.ui.editArea)
        self.assertEqual(self.window.ui.editArea.alignment(), alignment)
        self.press(Qt.Key.Key_Backslash)
        self.assertIs(self.window.ui.splitter.widget(0), self.window.ui.previewArea2)
        orientation = self.window.ui.splitter.orientation()
        self.press(Qt.Key.Key_Q)
        self.assertNotEqual(self.window.ui.splitter.orientation(), orientation)

    def test_restart_retains_custom_keys_and_language_and_function_keys_work(self):
        self.window.set_shortcut("new_file", "F2")
        self.window.set_theme("legacy")
        self.window.set_language("en")
        restarted = self.new_window()
        self.assertEqual(restarted.shortcut_manager.bindings["new_file"], "F2")
        self.assertEqual(restarted.ui.menu.actions()[0].text(), "New file")
        self.assertEqual(restarted.ui.menu.actions()[0].shortcut().toString(), "F2")
        self.press(Qt.Key.Key_F2, Qt.KeyboardModifier.NoModifier, restarted)
        self.assertEqual(restarted.ui.tab_widget.count(), 2)


if __name__ == "__main__":
    unittest.main()
