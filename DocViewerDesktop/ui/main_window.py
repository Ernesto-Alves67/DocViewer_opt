from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import QMainWindow, QWidget


class ResizeGrip(QWidget):
    def __init__(self, window, edges, cursor):
        super().__init__(window)
        self.edges = edges
        self.setObjectName("resizeGrip")
        self.setStyleSheet("QWidget#resizeGrip { background: transparent; border: none; }")
        self.setCursor(cursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.window().windowHandle().startSystemResize(self.edges):
                event.accept()
                return
        super().mousePressEvent(event)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.border_size = 6
        left, right, top, bottom = Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge
        self.resize_grips = {
            edges: ResizeGrip(self, edges, cursor)
            for edges, cursor in (
                (left, Qt.SizeHorCursor), (right, Qt.SizeHorCursor),
                (top, Qt.SizeVerCursor), (bottom, Qt.SizeVerCursor),
                (top | left, Qt.SizeFDiagCursor), (bottom | right, Qt.SizeFDiagCursor),
                (top | right, Qt.SizeBDiagCursor), (bottom | left, Qt.SizeBDiagCursor),
            )
        }

    def update_title(self, new_title: str):
        """
        Atualiza o texto do título na barra de título.

        @param new_title: Novo texto para o título da janela.
        """
        self.title_label.setText(new_title)

    def set_content_layout(self, new_layout):
        """
        Substitui o layout do content_widget pelo novo_layout.
        """
        self.content_layout = new_layout
        current_layout = self.content_widget.layout()
        if current_layout is not None:
            current_layout.deleteLater()

        self.content_widget.setLayout(new_layout)

        new_layout.setContentsMargins(0, 0, 0, 0)
        new_layout.setSpacing(0)

    def _layout_grips(self):
        width, height = self.width(), self.height()
        border = self.border_size
        corner = 2 * border
        for edges, grip in self.resize_grips.items():
            horizontal = edges & (Qt.LeftEdge | Qt.RightEdge)
            vertical = edges & (Qt.TopEdge | Qt.BottomEdge)
            if horizontal and vertical:
                w = h = corner
            elif horizontal:
                w, h = border, height - 2 * corner
            else:
                w, h = width - 2 * corner, border
            x = corner
            y = corner
            if horizontal:
                x = 0 if edges & Qt.LeftEdge else width - w
            if vertical:
                y = 0 if edges & Qt.TopEdge else height - h
            grip.setGeometry(x, y, w, h)
            grip.setVisible(not (self.isMaximized() or self.isFullScreen()))
            grip.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout_grips()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            self._layout_grips()

    def toggle_maximize_restore(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def eventFilter(self, watched, event):
        if (event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton
                and watched is getattr(self, "title_bar", None)):
            return self.windowHandle().startSystemMove()
        return super().eventFilter(watched, event)


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
