"""Caracterização dos fluxos do editor sem inicializar Qt ou o WebEngine.

As classes são carregadas por AST para testar seus métodos com dependências
simuladas. Estes testes não substituem a validação da interface com PySide6.
Execute: python -m unittest discover -s DocViewerDesktop/tests -v
"""

import ast
import os
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, mock_open, patch


DESKTOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP))
from config.translations import tr


def load_methods(relative_path, class_name, dependencies):
    source = ast.parse((DESKTOP / relative_path).read_text(encoding="utf-8"))
    definition = next(node for node in source.body
                      if isinstance(node, ast.ClassDef) and node.name == class_name)
    definition.bases = []
    definition.body = [node for node in definition.body
                       if isinstance(node, ast.FunctionDef)]
    module = ast.Module(body=[definition], type_ignores=[])
    exec(compile(module, str(relative_path), "exec"), dependencies)
    return dependencies[class_name]


class TextEdit(Mock):
    pass


class EditorBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.dialog = Mock()
        self.message = Mock(Yes=1, No=2, Cancel=4)
        self.dependencies = {
            "os": os, "QTextEdit": TextEdit, "QFileDialog": self.dialog,
            "QMessageBox": self.message, "QWidget": Mock(),
            "QVBoxLayout": Mock(), "markdown": Mock(), "style_text_edit": "editor-style",
            "tr": tr,
        }
        core_class = load_methods(Path("editor/editor_core.py"), "MarkdownEditor", self.dependencies)
        edit_class = load_methods(Path("editor/actions/edit_actions.py"), "EditActionsMixin", self.dependencies)
        file_class = load_methods(Path("editor/actions/file_actions.py"), "FileActionsMixin", self.dependencies)
        editor_class = type("EditorUnderTest", (core_class, edit_class, file_class), {})
        self.editor = editor_class.__new__(editor_class)
        self.editor.theme_manager = SimpleNamespace(
            style_editor=lambda editor: editor.setStyleSheet("editor-style")
        )
        self.editor.file_watcher = Mock()
        self.editor.preferences = Mock()
        self.editor.file_watcher.files.return_value = []
        self.tab = Mock()
        self.text_edit = TextEdit()
        self.tab.layout.return_value.itemAt.return_value.widget.return_value = self.text_edit
        self.tabs = Mock()
        self.tabs.currentIndex.return_value = 0
        self.tabs.widget.return_value = self.tab
        self.editor.ui = SimpleNamespace(
            tab_widget=self.tabs, open_files={self.tab: ["/docs/test.md", True, False]},
            editArea=self.text_edit, splitter=Mock(), previewArea2=Mock(), new_file_count=0,
            sync_scroll=Mock(isChecked=Mock(return_value=False)),
        )

    def test_current_editor_missing_or_invalid(self):
        self.assertIsNone(self.editor.getCurrentTextEdit(-1))
        self.tabs.widget.assert_not_called()
        self.tabs.widget.return_value = None
        self.assertIsNone(self.editor.getCurrentTextEdit(0))
        self.tabs.widget.return_value = self.tab
        self.tab.layout.return_value = None
        self.assertIsNone(self.editor.getCurrentTextEdit(0))
        layout = Mock()
        self.tab.layout.return_value = layout
        layout.count.return_value = 0
        self.assertIsNone(self.editor.getCurrentTextEdit(0))
        layout.count.return_value = 1
        layout.itemAt.return_value.widget.return_value = object()
        self.assertIsNone(self.editor.getCurrentTextEdit(0))

    def test_current_editor_is_first_layout_widget(self):
        self.tab.layout.return_value.count.return_value = 1
        self.assertIs(self.editor.getCurrentTextEdit(0), self.text_edit)

    def test_modified_status_preserves_none_false_and_true(self):
        self.assertIsNone(self.editor.getCurrentFileModifiedStatus(-1))
        self.tabs.widget.assert_not_called()
        for status in (False, True):
            self.editor.ui.open_files[self.tab][1] = status
            self.assertIs(self.editor.getCurrentFileModifiedStatus(0), status)
        self.editor.ui.open_files.clear()
        self.assertIsNone(self.editor.getCurrentFileModifiedStatus(0))
        self.tabs.widget.return_value = None
        self.assertIsNone(self.editor.getCurrentFileModifiedStatus(0))

    def test_mark_modified_only_when_name_and_status_allow_it(self):
        for name, modified, expected in (
            ("/docs/test.md", False, True), ("test.md*", False, False),
            ("test.md", True, False),
        ):
            with self.subTest(name=name, modified=modified):
                self.tabs.setTabText.reset_mock()
                self.editor.ui.open_files[self.tab] = [name, modified, False]
                self.editor.verifyChangesAndSetTabName()
                if expected:
                    self.tabs.setTabText.assert_called_once_with(0, "test.md*")
                    self.assertTrue(self.editor.ui.open_files[self.tab][1])
                else:
                    self.tabs.setTabText.assert_not_called()
        self.editor.ui.open_files.clear()
        self.editor.verifyChangesAndSetTabName()

    def test_modified_title_preserves_incoming_path_split(self):
        file_path = r"C:\docs\test.md"
        self.editor.ui.open_files[self.tab] = [file_path, False, False]
        self.editor.verifyChangesAndSetTabName()
        self.tabs.setTabText.assert_called_once_with(0, file_path + "*")

    def test_save_existing_file_updates_state_after_write(self):
        self.text_edit.toPlainText.return_value = "# Conteúdo"
        opened = mock_open()
        effects = Mock()
        effects.attach_mock(opened.return_value.write, "write")
        effects.attach_mock(self.tabs.setTabText, "title")
        with patch.dict(self.dependencies, open=opened):
            self.editor.saveFile()
        opened.assert_called_once_with("/docs/test.md", "w", encoding="utf-8")
        self.assertEqual(effects.mock_calls, [call.write("# Conteúdo"), call.title(0, "test.md")])
        self.assertFalse(self.editor.ui.open_files[self.tab][1])
        opened.return_value.__exit__.assert_called_once()

    def test_save_write_error_propagates_without_changing_state(self):
        opened = mock_open()
        opened.return_value.write.side_effect = OSError("disk full")
        with patch.dict(self.dependencies, open=opened):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.editor.saveFile()
        self.assertTrue(self.editor.ui.open_files[self.tab][1])
        self.tabs.setTabText.assert_not_called()
        opened.return_value.__exit__.assert_called_once()

    def test_save_new_file_uses_dialog_and_invalid_existing_file_does_nothing(self):
        self.editor.saveFileDialog = Mock()
        self.editor.ui.open_files[self.tab][2] = True
        self.editor.saveFile()
        self.editor.saveFileDialog.assert_called_once_with()
        self.editor.saveFileDialog.reset_mock()
        self.editor.ui.open_files[self.tab] = ["", True, False]
        self.editor.saveFile()
        self.editor.saveFileDialog.assert_not_called()
        self.editor.ui.open_files[self.tab][0] = "/docs/test.md"
        self.tab.layout.return_value.itemAt.return_value.widget.return_value = object()
        self.editor.saveFile()
        self.tabs.setTabText.assert_not_called()

    def test_save_dialog_preserves_incoming_extension_path_and_cancel_behavior(self):
        for chosen, written in (("/docs/new", "/docs/new.md"),
                                ("/docs/new.md", "/docs/new.md"), ("", "")):
            with self.subTest(chosen=chosen):
                self.tabs.setTabText.reset_mock()
                self.tabs.setTabToolTip.reset_mock()
                original_metadata = ["Novo Arquivo", True, True]
                self.editor.ui.open_files[self.tab] = original_metadata.copy()
                self.dialog.getSaveFileName.return_value = (chosen, "")
                opened = mock_open()
                with patch.dict(self.dependencies, open=opened):
                    self.editor.saveFileDialog()
                if written:
                    opened.assert_called_once_with(written, "w", encoding="utf-8")
                    self.assertEqual(self.editor.ui.open_files[self.tab], [written, False, False])
                    self.tabs.setTabText.assert_called_once_with(0, written.split("/")[-1])
                    self.tabs.setTabToolTip.assert_called_once_with(0, written)
                else:
                    opened.assert_not_called()
                    self.assertEqual(self.editor.ui.open_files[self.tab], original_metadata)
                    self.tabs.setTabText.assert_not_called()
                    self.tabs.setTabToolTip.assert_not_called()

    def test_open_here_updates_content_before_tab_metadata(self):
        self.dialog.getOpenFileName.return_value = ("/docs/open.md", "")
        self.tab.layout.return_value.count.return_value = 1
        opened = mock_open(read_data="texto")
        effects = Mock()
        effects.attach_mock(opened.return_value.__exit__, "close")
        effects.attach_mock(self.text_edit.setPlainText, "content")
        effects.attach_mock(self.tabs.setTabText, "title")
        effects.attach_mock(self.tabs.setTabToolTip, "tooltip")
        with patch.dict(self.dependencies, open=opened, print=Mock()):
            self.editor.open_here(0)
        self.assertEqual(effects.mock_calls, [call.close(None, None, None), call.content("texto"),
                                            call.title(0, "open.md"), call.tooltip(0, "/docs/open.md")])
        self.assertEqual(self.editor.ui.open_files[self.tab], ["open.md", False, False])

    def test_open_here_cancel_invalid_tab_and_read_error(self):
        self.dialog.getOpenFileName.return_value = ("", "")
        opened = mock_open()
        with patch.dict(self.dependencies, open=opened):
            self.editor.open_here(0)
        opened.assert_not_called()
        self.tabs.widget.assert_not_called()
        self.dialog.getOpenFileName.return_value = ("bad.md", "")
        logged = Mock()
        with patch.dict(self.dependencies, open=Mock(side_effect=OSError("read failed")), print=logged), \
                patch.object(os.path, "exists", return_value=True):
            self.editor.open_here(0)
        logged.assert_called_once_with("Erro ao abrir o arquivo: read failed")
        self.tabs.widget.return_value = None
        with patch.dict(self.dependencies, open=opened, print=Mock()):
            self.editor.open_here(0)
        self.tabs.setTabText.assert_not_called()

    def test_open_here_preserves_watcher_before_read_and_skips_duplicates(self):
        self.dialog.getOpenFileName.return_value = ("/docs/open.md", "")
        self.tabs.widget.return_value = None
        for watched_files in ([], ["/docs/open.md"]):
            with self.subTest(watched_files=watched_files):
                self.editor.file_watcher.reset_mock()
                self.editor.file_watcher.files.return_value = watched_files
                opened = mock_open(read_data="texto")
                effects = Mock()
                effects.attach_mock(self.editor.file_watcher.files, "watched")
                effects.attach_mock(self.editor.file_watcher.addPath, "watch")
                effects.attach_mock(opened, "read")
                with patch.dict(self.dependencies, open=opened), \
                        patch.object(os.path, "exists", return_value=True):
                    self.editor.open_here(0)
                names = [entry[0] for entry in effects.mock_calls]
                self.assertEqual(names[:3] if not watched_files else names[:2],
                                 ["watched", "watch", "read"] if not watched_files else ["watched", "read"])
                if not watched_files:
                    self.editor.file_watcher.addPath.assert_called_once_with("/docs/open.md")
                else:
                    self.editor.file_watcher.addPath.assert_not_called()

    def test_open_here_watcher_failure_is_logged_and_read_continues(self):
        self.dialog.getOpenFileName.return_value = ("/docs/open.md", "")
        self.tabs.widget.return_value = None
        self.editor.file_watcher.addPath.side_effect = OSError("watch failed")
        opened = mock_open(read_data="texto")
        logged = Mock()
        with patch.dict(self.dependencies, open=opened, print=logged), \
                patch.object(os.path, "exists", return_value=True):
            self.editor.open_here(0)
        logged.assert_called_once_with("Erro ao adicionar path ao file_watcher: watch failed")
        opened.assert_called_once_with("/docs/open.md", "r", encoding="utf-8")

    def test_tab_creation_preserves_signal_and_registration_order(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                effects = Mock()
                tab, layout, text_edit = Mock(), Mock(), TextEdit()
                self.dependencies["QWidget"].return_value = tab
                self.dependencies["QVBoxLayout"].return_value = layout
                # Preserve isinstance checks in the other tests; creation uses a separate fixture.
                original_type = self.dependencies["QTextEdit"]
                self.dependencies["QTextEdit"] = Mock(return_value=text_edit)
                self.editor.ui.open_files = {}
                self.tabs.addTab.return_value = 2
                self.editor.updatePreview = Mock()
                self.editor.verifyChangesAndSetTabName = Mock()
                for name, operation in (("connect", text_edit.textChanged.connect),
                                        ("content", text_edit.setPlainText),
                                        ("add", self.tabs.addTab), ("select", self.tabs.setCurrentIndex),
                                        ("tooltip", self.tabs.setTabToolTip),
                                        ("focus", text_edit.setFocus)):
                    effects.attach_mock(operation, name)
                self.editor.generate_new_file_name = Mock(return_value="Novo Arquivo (1)")
                file = Mock(name="file")
                file.name = "/docs/open.md"
                file.read.return_value = "texto"
                if existing:
                    self.editor.open_file(file, "open.md", file.name)
                    metadata = [file.name, False, False]
                else:
                    self.editor.new_file()
                    metadata = ["Novo Arquivo (1)", False, True]
                calls = effects.mock_calls
                self.assertEqual([entry[0] for entry in calls],
                                 (["content", "add", "select", "tooltip", "focus", "connect"]
                                  if existing else ["add", "select", "focus", "connect"]))
                self.assertEqual(self.editor.ui.open_files[tab], metadata)
                self.editor.ui.editArea = text_edit
                text_edit.textChanged.connect.call_args.args[0]()
                self.editor.updatePreview.assert_called_once_with(text_edit)
                if existing:
                    self.editor.preferences.remember_file.assert_called_once_with(file.name)
                else:
                    self.assertIs(self.editor.actual_text_edit, text_edit)
                text_edit.setAcceptRichText.assert_called_once_with(False)
                layout.addWidget.assert_called_once_with(text_edit)
                layout.setContentsMargins.assert_called_once_with(4, 4, 4, 4)
                text_edit.setTabStopDistance.assert_called_once_with(32)
                self.dependencies["QTextEdit"] = original_type

    def test_preview_updates_modified_status_before_conversion(self):
        effects = Mock()
        for name in ("verifyChangesAndSetTabName", "getMarkdownText", "updateCompleteHtml"):
            operation = Mock()
            setattr(self.editor, name, operation)
            effects.attach_mock(operation, name)
        effects.attach_mock(self.text_edit.toPlainText, "text")
        effects.attach_mock(self.editor.ui.previewArea2.setHtml, "html")
        self.text_edit.toPlainText.return_value = "# título"
        self.editor.getMarkdownText.return_value = "<h1>título</h1>"
        self.editor.complete_html = "documento"
        self.editor.updatePreview(self.text_edit)
        self.assertEqual(effects.mock_calls, [call.text(), call.verifyChangesAndSetTabName(),
                                            call.getMarkdownText("# título"), call.updateCompleteHtml(),
                                            call.html("documento")])
        self.assertEqual(self.editor.html_text_, "<h1>título</h1>")


class FormattingBehaviorTests(unittest.TestCase):
    def test_formatting_with_and_without_selection_preserves_cursor_operations(self):
        cursor_types = SimpleNamespace(Left="left", Right="right", MoveAnchor="anchor",
                                       BlockUnderCursor="block")
        ui_class = load_methods(Path("editor/actions/edit_actions.py"), "EditActionsMixin", {
            "QTextCursor": cursor_types, "QtGui": SimpleNamespace(QTextCursor=cursor_types),
        })
        for method, selected, empty, movement in (
            ("addBold", "**texto**", "**", 2), ("addItalic", "_texto_", "_", 1),
            ("addLink", "[texto](url)", "[nome_link](url) ", 7),
            ("addQuote", "> texto", ">", None), ("addUnList", "- texto", "- ", None),
            ("addNList", "1. texto", "1.", None), ("addTaskList", "- [ ] texto", "- [ ] ", None),
        ):
            for selection in ("texto", ""):
                with self.subTest(method=method, selection=selection):
                    ui = ui_class()
                    ui.ui = SimpleNamespace(editArea=Mock())
                    cursor = ui.ui.editArea.textCursor.return_value
                    cursor.selectedText.return_value = selection
                    effects = Mock()
                    effects.attach_mock(cursor.insertText, "insert")
                    effects.attach_mock(cursor.movePosition, "move")
                    effects.attach_mock(ui.ui.editArea.setTextCursor, "cursor")
                    effects.attach_mock(ui.ui.editArea.setFocus, "focus")
                    getattr(ui, method)()
                    if selection:
                        expected = [call.insert(selected), call.focus()]
                    else:
                        expected = [call.insert(empty)]
                        if movement:
                            expected.append(call.move("left", "anchor", movement))
                        if method in ("addBold", "addItalic"):
                            expected.append(call.insert(empty))
                        expected.extend([call.cursor(cursor), call.focus()])
                    self.assertEqual(effects.mock_calls, expected)


if __name__ == "__main__":
    unittest.main()
