from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QWidget

from config.shortcuts import EDITOR_SHORTCUTS, SHORTCUTS, normalize_bindings
from config.translations import tr


class ShortcutManager(QObject):
    def __init__(self, window, file_actions, bindings):
        super().__init__(window)
        self.window = window
        self.enabled = True
        self.actions = dict(file_actions)
        self.editor_commands = {action_id for action_id, title, default in EDITOR_SHORTCUTS}
        callbacks = {
            "refresh_preview": lambda: window.updateAfterTabChange(window.ui.editArea),
            "swap_panels": window.swapWidgetOnSplitter,
            "toggle_orientation": window.toggle_splitter_orientation,
            "duplicate_lines": window.duplicate_lines,
            "delete_lines": window.delete_lines,
            "bold": window.addBold,
            "italic": window.addItalic,
            "code_block": window.add_code_block,
        }
        for action_id, title, default in SHORTCUTS:
            if action_id not in self.actions:
                action = QAction(tr(title), window)
                action.triggered.connect(callbacks[action_id])
                self.actions[action_id] = action
            action = self.actions[action_id]
            if action_id in self.editor_commands:
                action.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
                window.ui.tab_widget.addAction(action)
            else:
                action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
                window.addAction(action)
        self.set_bindings(bindings)
        QApplication.instance().installEventFilter(self)

    def set_bindings(self, bindings):
        self.bindings = normalize_bindings(bindings)
        for action_id, value in self.bindings.items():
            self.actions[action_id].setShortcut(QKeySequence(value))

    def set_enabled(self, enabled):
        self.enabled = enabled
        for action in self.actions.values():
            action.setEnabled(enabled)
        self.update_editor_actions()

    def update_editor_actions(self):
        for action_id in self.editor_commands | {"save_file", "refresh_preview"}:
            self.actions[action_id].setEnabled(self.enabled and self.window.ui.editArea is not None)

    def retranslate(self):
        for action_id, title, default in SHORTCUTS:
            self.actions[action_id].setText(tr(title))

    def eventFilter(self, watched, event):
        if (self.enabled and event.type() == QEvent.Type.ShortcutOverride
                and isinstance(watched, QWidget) and watched.window() is self.window):
            sequence = QKeySequence(event.keyCombination()).toString(QKeySequence.SequenceFormat.PortableText)
            action_id = next((key for key, value in self.bindings.items() if sequence and value == sequence), None)
            if action_id in self.editor_commands and not self.window.ui.tab_widget.isAncestorOf(watched):
                return False
            if action_id and self.actions[action_id].isEnabled():
                # Dá prioridade ao atalho configurado sobre comandos nativos do
                # QTextEdit, sem interceptar teclas enquanto Configurações está aberta.
                event.ignore()
                return True
        return super().eventFilter(watched, event)
