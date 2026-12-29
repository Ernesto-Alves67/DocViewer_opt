from PySide6 import QtCore, QtWidgets
from PySide6.QtGui import QIcon, QFont
from PySide6.QtWidgets import QSplitter, QSpinBox, QComboBox, QTextBrowser
from ui.ui_utils import *
from ui.ui_styles import *
from config.translations import tr
from ui.settings_page import SettingsPage
# from PySide6.QtWebEngineWidgets import QWebEngineView


class EditorTabBar(QtWidgets.QTabBar):
    def tabInserted(self, index):
        super().tabInserted(index)
        for side in (self.ButtonPosition.LeftSide, self.ButtonPosition.RightSide):
            native = self.tabButton(index, side)
            if native is not None:
                self.setTabButton(index, side, None)
                native.deleteLater()
        slot = QtWidgets.QWidget(self)
        slot.setObjectName("tabCloseSlot")
        slot.setFixedSize(38, 26)
        button = QtWidgets.QToolButton(slot)
        button.setObjectName("tabClose")
        button.setFixedSize(24,24)
        button.setIconSize(QtCore.QSize(12, 12))
        button.move(2, 1)
        button.setFocusPolicy(QtCore.Qt.NoFocus)
        button.clicked.connect(lambda: self._close_tab(slot))
        self.setTabButton(index, self.ButtonPosition.RightSide, slot)
        self._translate_close(slot)

    def _close_tab(self, slot):
        for index in range(self.count()):
            if self.tabButton(index, self.ButtonPosition.RightSide) is slot:
                self.tabCloseRequested.emit(index)
                return

    def _translate_close(self, slot):
        label = tr("Close tab")
        slot.setToolTip(label)
        button = slot.findChild(QtWidgets.QToolButton)
        button.setToolTip(label)
        button.setAccessibleName(label)

    def retranslate(self):
        for index in range(self.count()):
            close_button = self.tabButton(index, self.ButtonPosition.RightSide)
            if close_button is not None:
                self._translate_close(close_button)


class Ui_MainWindow(object):
    iconspath = resource_path("resources/icons_svg/")

    def setupUi(self, MainWindow):
        self.new_file_count = 0
        self.open_files = {}
        self.menu = None
        self.act_op_file = None
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(539, 307)

        self.centralwidget = QtWidgets.QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.centralVL = QtWidgets.QVBoxLayout(self.centralwidget)
        self.centralVL.setObjectName("centralVL")
        self.centralVL.setSpacing(0)
        self.centralVL.setContentsMargins(8, 0, 0, 8)

        # Frames for layouts
        # header_frame, buttons_frame
        self.header_frame = QtWidgets.QFrame(self.centralwidget)
        self.header_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.header_frame.setObjectName("header_frame")
        self.header_frame.setStyleSheet("QFrame#header_frame { border: none; }")
        # self.header_frame.setStyleSheet(self.style_button)
        # self.header_frame.setMinimumHeight(50)
        # self.header_frame.setObjectName("header_frame")
        self.buttons_frame = QtWidgets.QFrame(self.centralwidget)
        self.buttons_frame.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.buttons_frame.setObjectName("buttons_frame")
        self.buttons_frame.setStyleSheet("QFrame#buttons_frame { border: none; border-bottom: 1px solid #30363d; }")
        # self.buttons_frame.setMaximumHeight(50)
        # Layouts for components
        # editButtonsHL, headerVL, headerLayout
        self.headerVL = QtWidgets.QVBoxLayout(self.header_frame)
        self.headerVL.setObjectName("headerVL")
        self.editButtonsHL = QtWidgets.QHBoxLayout(self.buttons_frame)
        self.editButtonsHL.setObjectName("editButtonsHL")
        self.editButtonsHL.setSpacing(8)
        self.editButtonsHL.setContentsMargins(4, 8, 4, 10)

        self.headerVL.setContentsMargins(0, 0, 0, 0)
        #self.editButtonsHL.setContentsMargins(0, 0, 0, 0)

        # ===================== Header for headerVL
        self.headerLayout = QtWidgets.QHBoxLayout()
        self.headerLayout.setObjectName("headerLayout")
        self.headerLayout.setSpacing(6)
        self.headerLayout.setContentsMargins(4, 0, 0, 8)
        # ICON label
        self.icon_label = QtWidgets.QLabel(self.header_frame)
        self.icon_label.setStyleSheet(style_button)
        self.icon_label.setPixmap(QPixmap(resource_path('resources/icons_svg/docV_icon.png')).scaled(28, 28, QtCore.Qt.KeepAspectRatio))
        self.icon_label.setFixedSize(32, 30)
        self.icon_label.setAlignment(QtCore.Qt.AlignCenter)
        # FILE button
        self.file_btn = QtWidgets.QPushButton(self.header_frame)
        self.file_btn.setContentsMargins(0,0,0,0)
        self.file_btn.setText("File")
        self.file_btn.setFixedSize(64, 30)
        # SETTINGS button
        self.settings_btn = QtWidgets.QPushButton(self.header_frame)
        self.settings_btn.setObjectName("settingsButton")
        self.settings_btn.setFixedSize(40, 30)
        self.settings_btn.setIconSize(QtCore.QSize(18, 18))

        spacer = QtWidgets.QSpacerItem(0, 0, QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Minimum)
        # CLOSE WINDOW button
        self.close_btn = QtWidgets.QPushButton(self.header_frame)
        self.close_btn.setIcon(QIcon(
            loadSvgIconColored(self.iconspath+'close-new.svg')))
        self.close_btn.setObjectName("close_btn")
        self.close_btn.setStyleSheet(style_closeBTN)
        # self.close_btn.setStyleSheet(style_closeBTN)
        self.close_btn.setFixedSize(44, 30)
        self.close_btn.setIconSize(QtCore.QSize(16, 16))
        #self.close_btn.setToolTip("Close Window")
        # MINIMIZE WINDOW button
        self.minimize_btn = QtWidgets.QPushButton(self.header_frame)
        self.minimize_btn.setIcon(QIcon(
            loadSvgIconColored(self.iconspath+'mini-new.svg')))
        self.minimize_btn.setObjectName("minimize_btn")
        self.minimize_btn.setStyleSheet(style_m_M)
        self.minimize_btn.setFixedSize(44, 30)
        self.minimize_btn.setIconSize(QtCore.QSize(16, 16))
        #self.minimize_btn.setToolTip("Minimize Window")
        # MAXIMIZE WINDOW button
        self.maxmize_btn = QtWidgets.QPushButton(self.header_frame)
        self.maxmize_btn.setIcon(QIcon(
            loadSvgIconColored(self.iconspath+'maxi-new.svg',color='#ffffff')))
        self.maxmize_btn.setObjectName("maxmize_btn")
        self.maxmize_btn.setStyleSheet(style_m_M)
        self.maxmize_btn.setFixedSize(44, 30)
        self.maxmize_btn.setIconSize(QtCore.QSize(16, 16))
        #self.maxmize_btn.setToolTip("Maxmize Window")
        self.file_btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        # self.settings_btn.setSizePolicy(QtWidgets.QSizePolicy.Minimum, QtWidgets.QSizePolicy.Fixed)
        self.minimize_btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.maxmize_btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.close_btn.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        # self.header_frame.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)

        self.headerLayout.setAlignment(self.file_btn, QtCore.Qt.AlignLeft)
        # self.headerLayout.setAlignment(self.settings_btn, QtCore.Qt.AlignLeft)
        # adding widgets to layout
        self.headerLayout.addWidget(self.icon_label)
        self.headerLayout.addWidget(self.file_btn)
        self.headerLayout.addItem(spacer)
        self.headerLayout.addWidget(self.settings_btn)
        window_controls = QtWidgets.QHBoxLayout()
        window_controls.setContentsMargins(0, 0, 0, 0)
        window_controls.setSpacing(0)
        for button in (self.minimize_btn, self.maxmize_btn, self.close_btn):
            window_controls.addWidget(button)
        self.headerLayout.addLayout(window_controls)

        self.headerVL.addLayout(self.headerLayout)
        self.centralVL.addWidget(self.header_frame)
        MainWindow.title_bar = self.header_frame
        # ================= Fonte style and Size ===================
        self.fontSize_sp = QSpinBox(self.buttons_frame)
        self.fontSize_sp.setStyleSheet(style_spin_box)
        self.fontSize_sp.setToolTip("Tamanho do texto")
        self.fontSize_sp.setRange(8, 72)  # Define o intervalo do tamanho da fonte
        self.fontSize_sp.setValue(16)  # Define o valor padrão
        self.fontSize_sp.setFixedSize(72, 34)
        self.fontSize_sp.setAlignment(QtCore.Qt.AlignCenter)
        # self.fontSize_sp.valueChanged.connect(self.update_font_size)  # Conecta a mudança de valor ao método

        self.fontStyle_cb = QComboBox(self.buttons_frame)
        self.fontStyle_cb.setToolTip("Fonte do texto")
        self.fontStyle_cb.setFixedSize(160, 34)
        self.fontStyle_cb.setStyleSheet(style_utils)
        self.fontStyle_cb.addItems(["Arial", "Courier New", "Times New Roman"])
        # self.fontStyle_cb.currentIndexChanged.connect(self.update_font_style)
        
        self.editButtonsHL.addWidget(self.fontStyle_cb)
        self.editButtonsHL.addWidget(self.fontSize_sp)
        self.editButtonsHL.addSpacing(8)
        
        # ================= Markdown Utilities ========================
        self.heading_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.heading_btn.setObjectName(mark_btn_id)
        self.heading_btn.setStyleSheet(style_button2)
        self.heading_btn.setMinimumHeight(30)
        self.editButtonsHL.addWidget(self.heading_btn)
        self.heading_btn.setIcon(loadSvgIconColored(self.iconspath+'/bx-heading.svg'))
        self.heading_btn.setToolTip("Header text")
        
        self.bold_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.bold_btn.setObjectName(mark_btn_id)
        self.bold_btn.setMinimumHeight(30)
        self.bold_btn.setStyleSheet(style_button2)
        self.bold_btn.setIcon(loadSvgIconColored(self.iconspath+'/bold.svg'))
        self.bold_btn.setToolTip("Bold text")
        self.editButtonsHL.addWidget(self.bold_btn)
        
        self.italic_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.italic_btn.setObjectName(mark_btn_id)
        self.italic_btn.setStyleSheet(style_button2)
        self.italic_btn.setMinimumHeight(30)
        self.italic_btn.setMinimumWidth(15)
        self.italic_btn.setIcon(loadSvgIconColored(self.iconspath+'bx-italic.svg'))
        self.italic_btn.setToolTip("Italic Text")
        self.editButtonsHL.addWidget(self.italic_btn)
        
        self.quote_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.quote_btn.setObjectName(mark_btn_id)
        self.quote_btn.setStyleSheet(style_button2)
        self.quote_btn.setMinimumHeight(30)
        self.quote_btn.setIcon(loadSvgIconColored(self.iconspath+'bxs-quote-right.svg'))
        self.quote_btn.setToolTip("Block Quote")
        self.editButtonsHL.addWidget(self.quote_btn)
        
        self.link_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.link_btn.setObjectName(mark_btn_id)
        self.link_btn.setStyleSheet(style_button2)
        self.link_btn.setMinimumHeight(30)
        self.link_btn.setIcon(loadSvgIconColored(self.iconspath+'/bx-link.svg'))
        self.link_btn.setToolTip("refer a link")
        self.editButtonsHL.addWidget(self.link_btn)
        
        self.unList_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.unList_btn.setObjectName(mark_btn_id)
        self.unList_btn.setStyleSheet(style_button2)
        self.unList_btn.setMinimumHeight(30)


        self.unList_btn.setIcon(loadSvgIconColored(self.iconspath+'/menu.svg'))
        self.unList_btn.setToolTip("Unordered List")
        self.editButtonsHL.addWidget(self.unList_btn)

        self.nList_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.nList_btn.setObjectName(mark_btn_id)
        self.nList_btn.setStyleSheet(style_button2)
        self.nList_btn.setMinimumHeight(30)
        self.nList_btn.setIcon(loadSvgIconColored(self.iconspath+'/numbered-list.svg'))
        self.nList_btn.setText("")
        self.nList_btn.setToolTip("Numbered List")
        self.editButtonsHL.addWidget(self.nList_btn)
        
        self.taskList_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.taskList_btn.setObjectName(mark_btn_id)
        self.taskList_btn.setStyleSheet(style_button2)
        self.taskList_btn.setMinimumHeight(30)
        self.taskList_btn.setIcon(loadSvgIconColored(self.iconspath+'bxs-check.svg'))
        self.taskList_btn.setToolTip("Task List")
        self.editButtonsHL.addWidget(self.taskList_btn)

        self.code_btn = QtWidgets.QPushButton(self.buttons_frame)
        self.code_btn.setObjectName(mark_btn_id)
        self.code_btn.setStyleSheet(style_button2)
        self.editButtonsHL.addWidget(self.code_btn)
        for button in (self.code_btn, self.heading_btn, self.bold_btn, self.italic_btn, self.quote_btn,
                       self.link_btn, self.unList_btn, self.nList_btn, self.taskList_btn):
            button.setFixedSize(34, 34)
            button.setIconSize(QtCore.QSize(18, 18))
        self.editButtonsHL.addStretch()
        
        #========================================= adding input_frame to centralVL
        content = QtWidgets.QVBoxLayout()
        content.setContentsMargins(0, 0, 8, 0)
        content.setSpacing(0)
        self.centralVL.addLayout(content, 1)
        content.addWidget(self.buttons_frame)
        self.sync_scroll = QtWidgets.QCheckBox(self.centralwidget)
        self.sync_scroll.setMinimumHeight(30)
        content.addWidget(self.sync_scroll, 0, QtCore.Qt.AlignLeft)

        # ================= Spliter, InputArea(EditArea), tab_widget
        # editArea is for a tab on tab_widget, added on call of function new_file() defined in main.py
        self.tab_widget = QtWidgets.QTabWidget()
        self.tab_widget.setTabBar(EditorTabBar(self.tab_widget))
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabBar().setExpanding(False)
        self.tab_widget.setMinimumHeight(200)
        # self.tab_widget.setMaximumHeight(400)
        self.splitter = QSplitter(QtCore.Qt.Vertical)
        # self.splitter.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Expanding)
        self.splitter.setObjectName("mainSplitter")
        self.splitter.setStyleSheet(style_splitter)
        # self.editArea = QtWidgets.QTextEdit() #TextEditWithLineNumbers()
        # self.editArea.setStyleSheet("background-color: #DCDCDC; color: #000000;")
        # self.editArea.setObjectName("editArea")
        font = QFont()
        font.setPointSize(16)
        self.splitter.addWidget(self.tab_widget)
        #========================================= adding splitter to centralVL
        content.addWidget(self.splitter)
        self.settings_dialog = QtWidgets.QDialog(MainWindow)
        self.settings_dialog.setWindowModality(QtCore.Qt.WindowModal)
        self.settings_dialog.resize(740, 560)
        dialog_layout = QtWidgets.QVBoxLayout(self.settings_dialog)
        dialog_layout.setContentsMargins(0, 0, 0, 0)
        self.settings_page = SettingsPage(self.settings_dialog)
        dialog_layout.addWidget(self.settings_page)
        
        # self.previewArea = QWebEngineView()
        self.previewArea2 = QTextBrowser()
        self.previewArea2.setMinimumHeight(150)
        # self.previewArea2.setMaximumHeight(400)
        self.previewArea2.setStyleSheet(style_text_browse)
        # self.previewArea.setContentsMargins(5,5,5,5)
        # self.previewArea.setFocusPolicy(Qt.StrongFocus)
        # self.previewArea.setStyleSheet(self.style_preview)
        # self.previewArea.setContextMenuPolicy(QtCore.Qt.NoContextMenu) # Desabilita menu de contexto. 0=Qt.NoContextMenu
        #self.previewArea.loadFinished.connect(self.scroll_to_bottom)
        #========================================= adding previewArea to splitter
        # self.splitter.addWidget(self.previewArea)
        self.splitter.addWidget(self.previewArea2)
        # self.previewArea.installEventFilter(MainWindow)
        MainWindow.setCentralWidget(self.centralwidget)
        MainWindow.content_widget = self.splitter

        # self.statusbar = QtWidgets.QStatusBar(MainWindow)
        # self.statusbar.setObjectName("statusbar")
        # # self.statusbar.setStyleSheet("background-color: #dfe2e5;")
        # MainWindow.setStatusBar(self.statusbar)
        
        self.retranslateUi(MainWindow)
        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    #================ Função que traduz a UI
    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate
        MainWindow.setWindowTitle(_translate("MainWindow", "DocViewer"))
        self.file_btn.setText(tr("File"))
        self.settings_btn.setToolTip(tr("Settings"))
        self.settings_btn.setAccessibleName(tr("Settings"))
        self.settings_dialog.setWindowTitle(tr("Settings"))
        self.sync_scroll.setText(tr("Synchronize editor and preview scrolling"))
        self.code_btn.setAccessibleName(tr("Code block"))
        self.fontSize_sp.setToolTip(tr("Font size"))
        self.fontStyle_cb.setToolTip(tr("Font family"))
        for button, text in (
            (self.heading_btn, "Heading"), (self.bold_btn, "Bold"),
            (self.italic_btn, "Italic"), (self.quote_btn, "Quote"),
            (self.link_btn, "Link"), (self.unList_btn, "Unordered list"),
            (self.nList_btn, "Numbered list"), (self.taskList_btn, "Task list"),
            (self.code_btn, "Code block"), (self.close_btn, "Close"), (self.minimize_btn, "Minimize"),
            (self.maxmize_btn, "Maximize or restore"),
        ):
            button.setToolTip(tr(text))
        self.settings_page.retranslate()
        self.tab_widget.tabBar().retranslate()
        self.heading_btn.setText("")
        self.bold_btn.setText("")
        self.italic_btn.setText("")
        self.quote_btn.setText("")
        self.link_btn.setText("")
        self.unList_btn.setText("")
        self.nList_btn.setText("")
        self.taskList_btn.setText("")

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = QtWidgets.QMainWindow()
    ui = Ui_MainWindow()
    ui.setupUi(MainWindow)
    MainWindow.show()
    sys.exit(app.exec_())
