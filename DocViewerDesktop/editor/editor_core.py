from PySide6 import QtGui, QtCore
from PySide6.QtCore import Qt, QEvent, QFileSystemWatcher
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QTextEdit
from notifypy import Notify
import re

from config.preferences import Preferences
from config.translations import LanguageManager, tr
from editor.actions.edit_actions import EditActionsMixin
from editor.actions.file_actions import FileActionsMixin
from ui.main_window import MainWindow
from ui.ui_docV import Ui_MainWindow
from ui.themes import ThemeManager


class MarkdownEditor(MainWindow, EditActionsMixin, FileActionsMixin):
    
    def __init__(self, file_to_open=None):
        super().__init__()
        self.preferences = Preferences()
        self.language_manager = LanguageManager()
        self.language_manager.set_language(self.preferences.language)
        self.theme_manager = ThemeManager(QApplication.instance())
        self.theme_manager.set_theme(self.preferences.theme)
        self.tray_icon = None
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.file_watcher = QFileSystemWatcher(self)
        # self.file_watcher.addPath(self.current_file_path)
        self._file_change_timers = {}
        self.file_watcher.fileChanged.connect(self._on_file_changed)


        self.html_text_ = ""
        self.complete_html = ""
        self.actual_text_edit = QTextEdit()
        self.openSyntaxFileFlag = False
        self._mousePressPos = None

        self.init_ui()
        # self.init_tray_icon()

        self.connect_buttons()
        self.ui.settings_page.set_preferences(self.preferences.theme, self.preferences.language)
        self.ui.settings_btn.toggled.connect(self.show_settings)
        self.ui.settings_page.back_requested.connect(self.show_editor)
        self.ui.settings_page.theme_changed.connect(self.set_theme)
        self.ui.settings_page.language_changed.connect(self.set_language)
        self.theme_manager.apply_to_window(self)
        if file_to_open:
            self.open_initial_File(file_path_str=file_to_open)
        self.setFocus()
        self.ui.header_frame.installEventFilter(self)
        self.ui.tab_widget.installEventFilter(self)
        self.ui.splitter.installEventFilter(self)
        self.ui.previewArea2.installEventFilter(self)
        self.ui.tab_widget.installEventFilter(self)
        self.ui.editArea.installEventFilter(self)

    def show_settings(self, visible=True):
        with QtCore.QSignalBlocker(self.ui.settings_btn):
            self.ui.settings_btn.setChecked(visible)
        self.ui.buttons_frame.setVisible(not visible)
        self.ui.content_stack.setCurrentWidget(self.ui.settings_page if visible else self.ui.splitter)

    def show_editor(self):
        self.show_settings(False)

    def _save_preferences(self):
        successful = self.preferences.save(self.theme_manager.theme_id, self.language_manager.language)
        self.ui.settings_page.set_save_status(successful)

    def set_theme(self, theme_id):
        self.theme_manager.set_theme(theme_id)
        self.theme_manager.apply_to_window(self)
        self.ui.settings_page.set_preferences(theme_id, self.language_manager.language)
        if self.ui.editArea is not None:
            self.updateAfterTabChange(self.ui.editArea)
        self._save_preferences()

    def set_language(self, language):
        self.language_manager.set_language(language)
        self.ui.retranslateUi(self)
        self.ui.settings_page.set_preferences(self.theme_manager.theme_id, language)
        for action, text in zip(self.ui.menu.actions(), ("New file", "Open file", "Save file")):
            action.setText(tr(text))
        for tab, file_info in self.ui.open_files.items():
            if not file_info[2]:
                continue
            generated_name = re.fullmatch(r"(?:Novo Arquivo|New File) \((\d+)\)", file_info[0])
            if generated_name is None:
                continue
            file_info[0] = f"{tr('New File')} ({generated_name.group(1)})"
            index = self.ui.tab_widget.indexOf(tab)
            suffix = "*" if file_info[1] else ""
            self.ui.tab_widget.setTabText(index, file_info[0] + suffix)
        self._save_preferences()

    def _on_file_changed(self, path):
        """Internal slot connected to QFileSystemWatcher.fileChanged.
        Coalesces rapid multiple events for the same path using a single-shot QTimer.
        After the timer times out, the real handler `handle_file_change` is invoked once.
        """
        try:
            # If a timer already exists for this path, restart it (coalesce events)
            timer = self._file_change_timers.get(path)
            if timer is None:
                timer = QtCore.QTimer(self)
                timer.setSingleShot(True)
                # Capture `path` default argument to avoid late-binding in lambda
                timer.timeout.connect(lambda p=path: self._on_file_change_timeout(p))
                self._file_change_timers[path] = timer
            else:
                timer.stop()
            # Start or restart the timer (300ms debounce)
            timer.setInterval(300)
            timer.start()
        except Exception as e:
            print(f"Erro ao agendar debounce de fileChanged: {e}")

    def _on_file_change_timeout(self, path):
        """Called after debounce timeout for a given path; invokes the public handler."""
        # Remove timer reference
        timer = self._file_change_timers.pop(path, None)
        if timer:
            timer.stop()
            timer.deleteLater()
        try:
            self.handle_file_change2(path)
        except Exception as e:
            print(f"Erro ao tratar mudança de arquivo ({path}): {e}")

    def connect_buttons(self):
        self.ui.close_btn.clicked.connect(lambda: self.close())
        self.ui.minimize_btn.clicked.connect(lambda: self.showMinimized())
        self.ui.maxmize_btn.clicked.connect(lambda: self.toggle_maximize_restore())

    def keyPressEvent(self, event):
        if event.type() == QEvent.KeyPress:
            match (event.key(), event.modifiers()):
                case (Qt.Key_N, Qt.ControlModifier): self.new_file()
                case (Qt.Key_O, Qt.ControlModifier): self.showDialogAndOpenFile()
                case (Qt.Key_S, Qt.ControlModifier): self.saveFile()
                case (Qt.Key_R, Qt.ControlModifier): self.updatePreview(self.actual_text_edit)
                case (Qt.Key_Backslash, Qt.ControlModifier): self.swapWidgetOnSplitter()
                case (Qt.Key_Q, Qt.ControlModifier): self.toggle_splitter_orientation()
                # case (Qt.Key_H, Qt.ControlModifier): self.syntaxHelpAndHints()
                # case (Qt.Key_J, Qt.ControlModifier): self.removeSyntaxAndHint()
        super().keyPressEvent(event)

    def updateAfterTabChange(self, textEdit):
        plain_text = textEdit.toPlainText()
        self.html_text_ = self.getMarkdownText(plain_text)
        self.updateCompleteHtml()
        self.ui.previewArea2.setHtml(self.complete_html)
            
    def inteliComplete(self):
        cursor = self.ui.editArea.textCursor()
        cursor.movePosition(QTextCursor.EndOfLine)
        
        actual_line = cursor.block().text().strip()
        previous_line = cursor.block().previous().text().strip()  # Obtém o texto da linha anterior
        #next_line = cursor.block().next().text().strip()
        #print("actual line", actual_line)
        if previous_line.startswith("-"):
            if(len(previous_line) > 2 and previous_line[2] == '['):
                cursor.insertText("- [ ] ")
            else:
                if(actual_line.startswith("-")):
                    cursor.movePosition(QtGui.QTextCursor.EndOfLine)
                else:
                    cursor.insertText("- ")
        elif previous_line.startswith(">"):
            cursor.insertText("> ")
        elif previous_line.startswith("_"):
            cursor.insertText("_ ")
        elif previous_line.startswith("*"):
            cursor.insertText("* ")
        elif previous_line.startswith("1."):
            cursor.insertText("1. ")
        elif previous_line.startswith("- "):
            cursor.insertText("- [ ] ")
        
        ##cursor.movePosition(QtGui.QTextCursor.StartOfLine, QtGui.QTextCursor.MoveAnchor)
        self.ui.editArea.setTextCursor(cursor) 

    def getCurrentTextEdit(self, current_index):
        """Recupera o QTextEdit da aba atualmente selecionada"""
        if current_index == -1:
            return None

        current_tab = self.ui.tab_widget.widget(current_index)
        if current_tab is None:
            return None

        layout = current_tab.layout()
        if layout is None or layout.count() <= 0:
            return None

        # O editor ocupa a primeira posição do layout da aba.
        text_edit = layout.itemAt(0).widget()
        if isinstance(text_edit, QTextEdit):
            return text_edit

        return None

        # ================ Dinamicidade UI

    def swapWidgetOnSplitter(self):
        # Obtém os índices atuais dos widgets no splitter
        index_tabWidget = self.ui.splitter.indexOf(self.ui.tab_widget)
        index_preview_area = self.ui.splitter.indexOf(self.ui.previewArea2)
        # print(index_tabWidget, "wid_1", sep="|")
        # print(index_preview_area, "wid_2", sep="|")
        if index_tabWidget < index_preview_area:
            # Remove os widgets temporariamente
            self.ui.splitter.widget(index_tabWidget).setParent(None)
            self.ui.splitter.widget(index_preview_area - 1).setParent(None)
            # Adiciona os widgets de volta em ordem trocada
            self.ui.splitter.insertWidget(index_tabWidget, self.ui.previewArea2)
            self.ui.splitter.insertWidget(index_preview_area, self.ui.tab_widget)
        else:
            self.ui.splitter.widget(index_tabWidget - 1).setParent(None)
            self.ui.splitter.widget(index_preview_area).setParent(None)
            # Adiciona os widgets de volta em ordem trocada
            self.ui.splitter.insertWidget(index_tabWidget, self.ui.previewArea2)
            self.ui.splitter.insertWidget(index_preview_area, self.ui.tab_widget)

    def toggle_splitter_orientation(self):
        # Alterna a orientação do splitter entre horizontal e vertical
        if self.ui.splitter.orientation() == QtCore.Qt.Horizontal:
            self.ui.splitter.setOrientation(QtCore.Qt.Vertical)
        else:
            self.ui.splitter.setOrientation(QtCore.Qt.Horizontal)
            # self.splitter.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)


    # def scroll_to_bottom(self, ok):
    #     """
    #     Executa JavaScript para scrollar a página para o final.
    #
    #     Args:
    #         ok (bool): True se o carregamento foi bem-sucedido, False caso contrário.
    #     """
    #     if ok:
    #         javascript_code = "window.scrollTo(0, document.body.scrollHeight);"
    #         self.previewArea.page().runJavaScript(javascript_code)
    #     else:
    #         print("Erro ao carregar a página.")


    def handle_file_change2(self, path):
        """
        Lança uma notificação usando o serviço D-Bus 'org.freedesktop.Notifications'.
        """
        title = tr("DocViewer - File modified")
        message = tr("The file {path} was modified on disk by another program. Changes loaded automatically.", path=path)

        # 1. Cria a instância de notificação
        notifier = Notify()

        # 2. Configura a notificação
        notifier.application_name = "Markdown Editor"
        notifier.icon = "/home/ernesto-dev/Documentos/labs/python_lab/DocViewer/DocViewerDesktop/resources/icons_svg/not_icon.png"  # Caminho para o ícone do app
        notifier.audio = "/home/ernesto-dev/Músicas/doc-notify-sound2.wav"
        notifier.title = title
        notifier.message = message

        # 3. Envia a notificação
        notifier.send(block=False)
