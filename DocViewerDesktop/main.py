import sys

from ui.startup import StartupProgress

def main():
    progress = StartupProgress()
    try:
        progress.show_status()
        from PySide6.QtCore import QEventLoop
        from PySide6.QtWidgets import QApplication
        from editor.editor_core import MarkdownEditor
        progress.advance()
        app = QApplication(sys.argv)
        progress.advance()
        editor = MarkdownEditor(startup_step=progress.advance)
        editor.show()
        app.processEvents(QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents)
        progress.advance()
    finally:
        progress.close()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
