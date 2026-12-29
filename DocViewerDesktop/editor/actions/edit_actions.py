import os
import re

import markdown
from PySide6 import QtGui, QtCore
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QTextCursor
from PySide6.QtWidgets import QMenu, QMessageBox
from config.translations import tr


class EditActionsMixin:

    def __init__(self):
        self.has_open_menu = False

    def init_ui(self):
        self.ui.menu = self.create_file_menu()
        # self.ui.splitter.setStyleSheet("QSplitter::handle {background-color:#dfe2e5; height: 30px;}")
        # self.ui.previewArea.setZoomFactor(0.8)
        self.setGeometry(100, 100, 800, 600)
        self.setWindowTitle('DocViewer')

        self.ui.heading_btn.clicked.connect(self.addHeader)
        self.ui.bold_btn.clicked.connect(self.addBold)
        self.ui.italic_btn.clicked.connect(self.addItalic)
        self.ui.quote_btn.clicked.connect(self.addQuote)
        self.ui.link_btn.clicked.connect(self.addLink)
        self.ui.unList_btn.clicked.connect(self.addUnList)
        self.ui.nList_btn.clicked.connect(self.addNList)
        self.ui.taskList_btn.clicked.connect(self.addTaskList)
        self.ui.code_btn.clicked.connect(self.add_code_block)
        self.ui.fontStyle_cb.currentIndexChanged.connect(self.update_font_style)
        self.ui.fontSize_sp.valueChanged.connect(self.update_font_size)
        # self.ui.menu.aboutToHide.connect(self.menu_closed)
        self.ui.file_btn.clicked.connect(self.show_menu)
        self.ui.tab_widget.tabCloseRequested.connect(self.close_tab)
        self.ui.tab_widget.currentChanged.connect(self.onTabChange)
        self.ui.tab_widget.tabBar().setContextMenuPolicy(Qt.CustomContextMenu)
        self.ui.tab_widget.tabBar().customContextMenuRequested.connect(self.onTabRightClick)
        self.new_file()

    def create_file_menu(self):
        menu = QMenu(self)
        new_file_act = QAction(tr("New file"), self)
        new_file_act.triggered.connect(self.new_file)
        menu.addAction(new_file_act)

        open_file_act = QAction(tr("Open file"), self)
        open_file_act.triggered.connect(self.showDialogAndOpenFile)
        menu.addAction(open_file_act)

        save_file_act = QAction(tr("Save file"), self)
        save_file_act.triggered.connect(self.saveFile)
        menu.addAction(save_file_act)
        self.file_shortcut_actions = {
            "new_file": new_file_act, "open_file": open_file_act, "save_file": save_file_act,
        }

        self.recent_separator = menu.addSeparator()
        self.recent_menu = menu.addMenu(tr("Recent files"))
        menu.aboutToShow.connect(self.populate_recent_files)
        return menu

    def populate_recent_files(self):
        self.recent_menu.clear()
        paths = self.preferences.recent_files()
        self.recent_separator.setVisible(bool(paths))
        self.recent_menu.menuAction().setVisible(bool(paths))
        for path in paths:
            action = self.recent_menu.addAction(path.replace("&", "&&"))
            action.triggered.connect(lambda checked=False, path=path: self.open_recent_file(path))

    def open_recent_file(self, path):
        try:
            with open(path, encoding="utf-8") as file:
                self.open_file(file, os.path.basename(path), path)
        except (OSError, UnicodeError):
            QMessageBox.warning(self, tr("Open file"), tr("Could not open {path}.", path=path))

    def show_menu(self):
        self.ui.menu.exec(self.ui.file_btn.mapToGlobal(self.ui.file_btn.rect().bottomLeft()))
        # if not self.has_open_menu:
        #     self.has_open_menu = True
        # else:
        #     self.ui.has_open_menu = False
        #     self.ui.menu.close()

    def menu_closed(self):
        """
        Slot chamado quando o menu está prestes a ser escondido,
        seja por clique em uma ação ou clique fora.
        """
        if self.has_open_menu:
            self.has_open_menu = False

    def onTabChange(self, index):
        self.ui.editArea = self.getCurrentTextEdit(index)
        self.ui.buttons_frame.setEnabled(self.ui.editArea is not None)
        if hasattr(self, "shortcut_manager"):
            self.shortcut_manager.update_editor_actions()
        if self.ui.editArea is not None:
            self.updateAfterTabChange(self.ui.editArea)
        else:
            self.ui.previewArea2.clear()
        print(f"Aba mudada: {index}")

    def onTabRightClick(self, position):
        """Exibe um diálogo para renomear arquivo ao clicar com o botão direito em cima da aba"""
        tab_index = self.ui.tab_widget.tabBar().tabAt(position)
        tab_widget = self.ui.tab_widget.widget(tab_index)
        if tab_index != -1:
                    # Cria o menu de contexto
            menu = QMenu(self)

            rename_action = QAction(tr("Rename file"), self)
            rename_action.triggered.connect(lambda: self.renameTab(tab_index, tab_widget))

            open_action = QAction(tr("Open here"), self)
            open_action.triggered.connect(lambda: self.open_here(tab_index))

            save_action = QAction(tr("Save file"), self)
            save_action.triggered.connect(lambda: self.saveFile())

            # Adiciona as ações ao menu
            menu.addAction(rename_action)
            menu.addAction(open_action)
            menu.addAction(save_action)
            #menu.addSeparator()  # Adiciona um separador visual
            

            # Exibe o menu de contexto na posição do cursor
            menu.exec_(self.ui.tab_widget.tabBar().mapToGlobal(position))

    def eventFilter(self, obj, event):
        if obj == self.actual_text_edit and event.type() == QtCore.QEvent.KeyRelease and event.key() == QtCore.Qt.Key_Return:
            self.inteliComplete()
        return super().eventFilter(obj, event)
    
    def inteliComplete(self):
        cursor = self.actual_text_edit.textCursor()
        cursor.movePosition(QtGui.QTextCursor.EndOfLine)  # Move o cursor para o final da linha atual
        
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
        self.actual_text_edit.setTextCursor(cursor)
    
    def getMarkdownText(self, input_text):
        mkd_text = markdown.markdown(input_text, extensions=['extra', 'tables','fenced_code', 'codehilite'])
        parts = re.split(r"(<pre\b.*?</pre>|<code\b.*?</code>)", mkd_text, flags=re.S)
        for index in range(0, len(parts), 2):
            parts[index] = parts[index].replace('[ ]', '<input type="checkbox" disabled>').replace(
                '[x]', '<input type="checkbox" disabled checked>')
        return "".join(parts)
    
    def updatePreview(self, text_edit):
        """Atualiza a visualização com base no conteúdo do QTextEdit fornecido"""
        markdown_text = text_edit.toPlainText()
        self.verifyChangesAndSetTabName()
        self.html_text_ = self.getMarkdownText(markdown_text)
        self.updateCompleteHtml()
        self.render_preview(text_edit)

    def updateCompleteHtml(self):
        """Atualiza e redefine o conteúdo de complete_html"""
        self.complete_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji";
                    line-height: 1.6;
                    padding: 20px;
                    color: #E6edf3;
                    background-color: #161b22;
                    border: 1px solid #3399FF;
                }}
                h1, h2, h3, h4, h5, h6 {{
                    border-bottom: 1px solid #eaecef;
                    padding-bottom: 0.3em;
                }}
                h1 {{ font-size: 2em; }}
                h2 {{ font-size: 1.5em; }}
                h3 {{ font-size: 1.25em; }}
                blockquote {{
                    color: #848d97;
                    border-left: 0.25em solid #30363d;
                    padding: 0.5em 1em;
                }}
                ol {{
                    padding-left: 20px;           /* Recuo inicial da lista */
                    list-style-type: decimal;     /* Números padrão para a lista */
                    font-family: Arial, sans-serif; /* Fonte padrão */
                    line-height: 1.6;             /* Altura da linha para melhor legibilidade */
                }}
                ol ol {{
                    padding-left: 20px;           /* Recuo adicional para listas aninhadas */
                    list-style-type: lower-alpha; /* Letras minúsculas para segundo nível */
                           
                }}

                ol ol ol {{
                    padding-left: 20px;           /* Recuo adicional para listas de terceiro nível */
                    list-style-type: lower-roman; /* Números romanos minúsculos para terceiro nível */
                       
                }}
                code {{
                    font-family: ui-monospace, SFMono-Regular, SF Mono, Menlo, Consolas, "Liberation Mono", monospace;
                    padding: .2em .4em;
                    margin: 0;
                    font-size: 85%;
                    white-space: pre-wrap;
                    background-color: #afb8c133;
                    border-radius: 6px;
                    display: inline-block;
                }}
                pre code {{
                    background-color: #30363d;
                    padding: 0;
                    font-size: 100%;
                }}
                .codehilite
                pre {{
                    overflow: auto;
                    overflow-x: auto;
                    overflow-y: auto;
                    display: block;
                    background-color: #30363d;
                    /*padding: 1em;*/
                    overflow: auto;
                }}
                .codehilite .k {{ color: #f92672; }}  /* Palavras-chave em rosa */
                .codehilite .c {{ color: #75715e; font-style: italic; }}  /* Comentários em cinza */
                .codehilite .n {{ color: #a6e22e; }}  /* Nomes de variáveis em verde */
                .codehilite .s {{ color: #e6db74; }}
                /* Palavras-chave (e.g., public, final, class) */
                .codehilite .kd {{ color: #f92672; font-weight: bold; }}  /* Palavras-chave em rosa */

                /* Nome de classes (e.g., SaberToothedCat) */
                .codehilite .nc {{ color: #a6e22e; font-weight: bold; }}  /* Nome de classes em verde claro */

                /* Nomes de variáveis ou tipos (e.g., Animal, System) */
                .codehilite .n {{ color: #66d9ef; }}  /* Nomes de variáveis em azul claro */

                /* Anotações (e.g., @Override) */
                .codehilite .nd {{ color: #ae81ff; font-style: italic; }}  /* Anotações em roxo claro */

                /* Tipos de retorno (e.g., void) */
                .codehilite .kt {{ color: #fd971f; }}  /* Tipos de retorno em laranja */

                /* Nomes de métodos ou funções (e.g., makeSound) */
                .codehilite .nf {{ color: #a6e22e; font-weight: bold; }}  /* Nomes de métodos em verde claro */

                /* Comentários */
                .codehilite .c1 {{ color: #75715e; font-style: italic; }}  /* Comentários em cinza */

                /* Atributos ou membros (e.g., out, println) */
                .codehilite .na {{ color: #f8f8f2; }}  /* Atributos em branco */

                .codehilite .p {{ color: #f8f8f2; }}  /* Pontuação em branco */

                /* Strings */
                .codehilite .s {{ color: #e6db74; }}  /* Strings em amarelo */

                /* Espaçamento (não precisa de estilização, mas está incluído para clareza) */
                .codehilite .w {{ color: inherit; }}  
                table {{
                    /*border-collapse: collapse;*/
                    border-spacing: 0;
                    max-width: 100%;
                    display: block;
                    overflow: auto;
                }}
                table th, table td {{
                    border: 1px solid #dfe2e5;
                    padding: 6px 13px;
                }}
                table tr {{
                    background-color: #161b22;
                    border-top: 1px solid #c6cbd1;
                }}
                table tr:nth-child(2n) {{
                    background-color: #30363d;
                }}
                input[type="checkbox"] {{
                    width: 1em;
                    height: 1em;
                    margin-right: 0.5em;
                    vertical-align: middle;
                    position: relative;
                    top: -0.1em;
                }}

            </style>
        </head>
        <body>
            {self.html_text_}
        </body>
        </html>
        """
        self.complete_html = self.theme_manager.preview_html(self.complete_html)
    
    def verifyChangesAndSetTabName(self):
        current_index = self.ui.tab_widget.currentIndex()
        current_tab = self.ui.tab_widget.widget(current_index)
        if current_tab not in self.ui.open_files:
            return

        file_path = self.ui.open_files[current_tab][0]
        is_modified = self.ui.open_files[current_tab][1]
        if not file_path.endswith('*') and not is_modified:
            file_name = file_path.split('/')[-1]
            self.ui.tab_widget.setTabText(current_index, f"{file_name}*")
            self.ui.open_files[current_tab][1] = True

    # ================Funções para os botoes de auxilio do Markdown
    def update_font_size(self):
        font = self.ui.editArea.font()
        font.setPointSize(self.ui.fontSize_sp.value())
        self.ui.editArea.setFont(font)

    def update_font_style(self):
        font = self.ui.editArea.font()
        font.setFamily(self.ui.fontStyle_cb.currentText())
        self.ui.editArea.setFont(font)

    def addHeader(self):
        cursor = self.ui.editArea.textCursor()
        selected_text = cursor.selectedText()
        if selected_text:
            cursor.insertText(f"# {selected_text}")
            self.ui.editArea.setFocus()
        else:
            current_line = cursor.block().text().strip()
            if current_line.startswith("#"):
                new_line = current_line.replace("#", "## ", 1)
                cursor.select(QTextCursor.BlockUnderCursor)
                cursor.removeSelectedText()
                cursor.insertText(new_line)
                cursor.movePosition(QtGui.QTextCursor.Right, QtGui.QTextCursor.MoveAnchor, 1)
                self.ui.editArea.setTextCursor(cursor)
                self.ui.editArea.setFocus()
            else:
                cursor.insertText("# ")
                cursor.movePosition(QtGui.QTextCursor.Right, QtGui.QTextCursor.MoveAnchor, 1)
                self.ui.editArea.setTextCursor(cursor)
                self.ui.editArea.setFocus()

    def addBold(self):
        self._wrap_markdown_selection("**")

    def _line_cursor(self):
        cursor = self.ui.editArea.textCursor()
        doc = cursor.document()
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        first = doc.findBlock(start)
        # A selection ending at the start of the next line excludes that line.
        last = doc.findBlock(max(start, end - 1))
        cursor.setPosition(first.position())
        cursor.setPosition(last.position() + last.length() - 1, QTextCursor.KeepAnchor)
        return cursor

    def duplicate_lines(self):
        cursor = self._line_cursor()
        lines = cursor.selectedText()
        cursor.setPosition(cursor.selectionEnd())
        cursor.insertText("\n" + lines)
        self.ui.editArea.setTextCursor(cursor)

    def delete_lines(self):
        cursor = self._line_cursor()
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        if end < cursor.document().characterCount() - 1:
            cursor.setPosition(end + 1, QTextCursor.KeepAnchor)
        elif start:
            cursor.setPosition(start - 1)
            cursor.setPosition(end, QTextCursor.KeepAnchor)
        cursor.removeSelectedText()
        self.ui.editArea.setTextCursor(cursor)

    def add_code_block(self):
        editor = self.ui.editArea
        cursor = editor.textCursor()
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        selected = cursor.selectedText().replace("\u2029", "\n")
        doc = editor.document()
        before = "\n" if start > doc.findBlock(start).position() else ""
        after = "\n" if end < doc.findBlock(end).position() + doc.findBlock(end).length() - 1 else ""
        longest = max((len(run) for run in re.findall(r"`+", selected)), default=0)
        fence = "`" * max(3, longest + 1)
        closing = "" if selected.endswith("\n") else "\n"
        cursor.insertText(f"{before}{fence}\n{selected}{closing}{fence}{after}")
        if not selected:
            cursor.setPosition(start + len(before) + len(fence) + 1)
        editor.setTextCursor(cursor)
        editor.setFocus()

    def addItalic(self):
        self._wrap_markdown_selection("_")

    def addLink(self):
        cursor = self.ui.editArea.textCursor()
        selected_text = cursor.selectedText()
        if selected_text:
            cursor.insertText(f"[{selected_text}](url)")
            self.ui.editArea.setFocus()
        else:
            cursor.insertText("[nome_link](url) ")
            cursor.movePosition(QtGui.QTextCursor.Left, QtGui.QTextCursor.MoveAnchor, 7)
            self.ui.editArea.setTextCursor(cursor)
            self.ui.editArea.setFocus()

    def addQuote(self):
        self._insert_markdown_prefix("> ", ">")

    def addUnList(self):
        self._insert_markdown_prefix("- ", "- ")

    def addNList(self):
        self._insert_markdown_prefix("1. ", "1.")

    def addTaskList(self):
        self._insert_markdown_prefix("- [ ] ", "- [ ] ")

    def _wrap_markdown_selection(self, marker):
        cursor = self.ui.editArea.textCursor()
        selected_text = cursor.selectedText()
        if selected_text:
            cursor.insertText(f"{marker}{selected_text}{marker}")
            self.ui.editArea.setFocus()
            return

        cursor.insertText(marker)
        cursor.movePosition(QtGui.QTextCursor.Left, QtGui.QTextCursor.MoveAnchor, len(marker))
        cursor.insertText(marker)
        self.ui.editArea.setTextCursor(cursor)
        self.ui.editArea.setFocus()

    def _insert_markdown_prefix(self, prefix, empty_text):
        cursor = self.ui.editArea.textCursor()
        selected_text = cursor.selectedText()
        if selected_text:
            cursor.insertText(f"{prefix}{selected_text}")
            self.ui.editArea.setFocus()
            return

        cursor.insertText(empty_text)
        self.ui.editArea.setTextCursor(cursor)
        self.ui.editArea.setFocus()
