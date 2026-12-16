from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QTranslator


PORTUGUESE = {
    "File": "Arquivo",
    "Settings": "Configurações",
    "Customize your workspace": "Personalize seu espaço de trabalho",
    "Appearance": "Aparência",
    "Theme": "Tema",
    "High contrast": "Alto contraste",
    "Neutral light": "Claro neutro",
    "Neutral dark": "Escuro neutro",
    "Legacy": "Legacy",
    "The original theme, with dark surfaces and blue accents.": "O tema original, com superfícies escuras e destaques azuis.",
    "Light surfaces and soft gray borders.": "Superfícies claras e bordas em cinza suave.",
    "Balanced dark grays for a discreet workspace.": "Tons de cinza escuro para um ambiente discreto.",
    "Classic gray controls, a light editor and a dark preview.": "Controles cinza clássicos, editor claro e prévia escura.",
    "Language": "Idioma",
    "Interface language": "Idioma da interface",
    "Changes are applied and saved automatically.": "As alterações são aplicadas e salvas automaticamente.",
    "Could not save your preferences. Check the settings folder permissions.": "Não foi possível salvar suas preferências. Verifique as permissões da pasta de configurações.",
    "Back to editor": "Voltar ao editor",
    "New file": "Novo arquivo",
    "New File": "Novo Arquivo",
    "Open file": "Abrir Arquivo",
    "Save file": "Salvar Arquivo",
    "Rename file": "Renomear arquivo",
    "Open here": "Abrir aqui",
    "New file name:": "Novo nome para o arquivo:",
    "Modified file": "Arquivo Modificado",
    "The file has been modified. Do you want to save the changes?": "O arquivo foi modificado. Deseja salvar as alterações?",
    "Markdown Files (*.md);;All Files (*)": "Arquivos Markdown (*.md);;Todos os arquivos (*)",
    "All Files (*);;Text Files (*.txt);;Markdown Files (*.md)": "Todos os Arquivos (*);;Arquivos de Texto (*.txt);;Arquivos Markdown (*.md)",
    "Font size": "Tamanho do texto",
    "Font family": "Fonte do texto",
    "Heading": "Título",
    "Bold": "Negrito",
    "Italic": "Itálico",
    "Quote": "Citação",
    "Link": "Link",
    "Unordered list": "Lista com marcadores",
    "Numbered list": "Lista numerada",
    "Task list": "Lista de tarefas",
    "Minimize": "Minimizar",
    "Maximize or restore": "Maximizar ou restaurar",
    "Close": "Fechar",
    "Close tab": "Fechar aba",
    "DocViewer - File modified": "DocViewer - Arquivo Modificado",
    "The file {path} was modified on disk by another program. Changes loaded automatically.": "O arquivo {path} foi modificado no disco por um programa externo. Alterações carregadas automaticamente.",
    "Yes": "Sim",
    "No": "Não",
    "Cancel": "Cancelar",
}

_language = "pt_BR"
_qt_translator = None


def tr(text, **values):
    translated = PORTUGUESE.get(text, text) if _language == "pt_BR" else text
    return translated.format(**values) if values else translated


class LanguageManager:
    def __init__(self):
        self.language = "pt_BR"
        self.qt_translator = None

    def set_language(self, language):
        if language not in ("pt_BR", "en"):
            raise ValueError("Unsupported language")
        global _language, _qt_translator
        _language = language
        self.language = language
        app = QCoreApplication.instance()
        if app is None:
            return
        if _qt_translator is not None:
            app.removeTranslator(_qt_translator)
            _qt_translator.deleteLater()
        _qt_translator = None
        self.qt_translator = None
        if language == "pt_BR":
            translator = QTranslator(app)
            directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
            if translator.load(QLocale("pt_BR"), "qtbase", "_", directory):
                app.installTranslator(translator)
                self.qt_translator = translator
                _qt_translator = translator
