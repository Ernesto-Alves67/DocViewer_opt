from pathlib import Path

from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import QWidget

from config.preferences import THEME_IDS
from ui.ui_styles import style_text_edit
from ui.ui_utils import loadSvgIconColored, resource_path


THEME_CHOICES = (
    ("high_contrast", "High contrast", "The original theme, with dark surfaces and blue accents."),
    ("neutral_light", "Neutral light", "Light surfaces and soft gray borders."),
    ("neutral_dark", "Neutral dark", "Balanced dark grays for a discreet workspace."),
    ("legacy", "Legacy", "Classic gray controls, a light editor and a dark preview."),
)

PALETTES = {
    "high_contrast": dict(background="#0a0a0a", surface="#1c1c1c", text="#ffffff",
                          muted="#bbbbbb", border="#666666", accent="#3399ff",
                          selection="#007bff", selected_text="#ffffff", hover="#333333"),
    "neutral_light": dict(background="#f1f2f2", surface="#ffffff", text="#292d32",
                          muted="#5c636b", border="#b8bec5", accent="#566a7f",
                          selection="#dde4eb", selected_text="#202831", hover="#e4e8ec"),
    "neutral_dark": dict(background="#25282d", surface="#2e3238", text="#e7e9ec",
                         muted="#b3bac4", border="#555e69", accent="#a2afbf",
                         selection="#485563", selected_text="#ffffff", hover="#3b424b"),
    "legacy": dict(background="#757575", surface="#dcdcdc", text="#000000",
                   muted="#20262d", border="#252b32", accent="#735181",
                   selection="#c6b0d1", selected_text="#000000", hover="#919191"),
}

LEGACY_PREVIEW = dict(surface="#161b22", text="#e6edf3", background="#30363d",
                      border="#c6cbd1", muted="#aeb7c2", link="#79c0ff", visited="#d2a8ff")

LEGACY_STYLE = """
QFrame#header_frame { background-color: #dfe2e5; }
QFrame#header_frame QPushButton { background-color: #dfe2e5; color: #000000; }
QFrame#header_frame QPushButton:hover { background-color: #c7cbd0; }
QFrame#header_frame QPushButton#settingsButton:checked { background-color: #c6b0d1; }
QFrame#header_frame QPushButton#close_btn:hover { background-color: #c94b55; }
QFrame#buttons_frame { background-color: #757575; }
QPushButton#mark-btn { background-color: #757575; border: 2px solid #252b32; border-radius: 3px; }
QPushButton#mark-btn:hover { background-color: #919191; border: 2px solid #252b32; }
QComboBox, QSpinBox, QDoubleSpinBox, QDateTimeEdit { background-color: #8b8b8b; color: #000000; }
QTextEdit { background-color: #dcdcdc; color: #000000; border-radius: 10px; }
QTextBrowser { background-color: #161b22; color: #e6edf3; border-radius: 0; }
QWidget#settingsPage { background-color: #dcdcdc; }
QSplitter::handle {
    background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #dfe2e5, stop: 0.25 #c7a6d5, stop: 0.5 #3c3344,
        stop: 0.75 #c7a6d5, stop: 1 #dfe2e5);
    border: 1px solid #252b32;
    border-radius: 0;
}
QSplitter::handle:hover { background: #c7a6d5; }
"""

SETTINGS_STYLE = """
QWidget#tabCloseSlot, QToolButton#tabClose { background: transparent; border: none; padding: 0; }
QToolButton#tabClose { qproperty-icon: url("docviewericons:tab-close.svg"); }
QToolButton#tabClose:hover { background: #444444; border-radius: 4px; }
QLabel#settingsTitle { font-size: 22px; font-weight: bold; border: none; }
QLabel#settingsSubtitle { border: none; }
QWidget#settingsPage QLabel { border: none; background: transparent; }
QWidget#settingsPage QComboBox { padding: 4px 28px 4px 8px; }
QPushButton#settingsButton { padding: 0 10px; border-radius: 4px; }
QPushButton#settingsButton:checked { background: #252b33; border: 1px solid #3399ff; }
QPushButton#backToEditor { border: 1px solid #666666; border-radius: 4px; padding: 0 12px; }
QLineEdit#settingsSearch { padding: 0 10px; }
QListWidget#settingsNavigation { background: transparent; border: none; outline: none; }
QListWidget#settingsNavigation::item { padding: 10px 8px; margin-bottom: 4px; border: 1px solid transparent; border-radius: 4px; }
QListWidget#settingsNavigation::item:selected { background: #252b33; color: #ffffff; border-color: #3399ff; }
QListWidget#settingsNavigation::item:hover { background: #333333; }
QStackedWidget#settingsSections, QScrollArea#settingsSectionScroll { border: none; background: transparent; }
QScrollArea#settingsSectionScroll > QWidget > QWidget, QWidget#settingsSectionBody, QWidget#shortcutRow { background: transparent; }
QKeySequenceEdit { border: none; background: transparent; }
QKeySequenceEdit QLineEdit { padding: 6px 8px; }
QLabel#shortcutDefault { font-size: 11px; }
QLabel#shortcutError { color: #ffb4b4; }
QPushButton#restoreAllShortcuts { border: 1px solid #666666; border-radius: 4px; padding: 0 8px; }
QPushButton#restoreShortcut { border: 1px solid #666666; border-radius: 4px; padding: 0 8px; }
QWidget#settingsPage QPushButton:disabled { background: #1c1c1c; color: #888888; border: 1px solid #444444; }
"""


class ThemeManager:
    def __init__(self, app):
        self.app = app
        self.theme_id = "high_contrast"
        self.base_stylesheet = Path(resource_path("ui/dark-high-v0.qss")).read_text(encoding="utf-8")

    def set_theme(self, theme_id):
        if theme_id not in THEME_IDS:
            raise ValueError("Unsupported theme")
        self.theme_id = theme_id
        self.app.setStyleSheet(self.base_stylesheet + SETTINGS_STYLE + self.overrides())
        colors = PALETTES[theme_id]
        palette = QPalette(self.app.palette())
        for role, color in (
            (QPalette.ColorRole.Window, "background"), (QPalette.ColorRole.Base, "surface"),
            (QPalette.ColorRole.AlternateBase, "background"), (QPalette.ColorRole.Button, "surface"),
            (QPalette.ColorRole.WindowText, "text"), (QPalette.ColorRole.Text, "text"),
            (QPalette.ColorRole.ButtonText, "text"), (QPalette.ColorRole.Highlight, "selection"),
            (QPalette.ColorRole.HighlightedText, "selected_text"),
        ):
            palette.setColor(role, QColor(colors[color]))
        self.app.setPalette(palette)

    def overrides(self):
        if self.theme_id == "high_contrast":
            return ""
        c = PALETTES[self.theme_id]
        suffix = "-dark" if self.theme_id in ("neutral_light", "legacy") else ""
        stylesheet = f"""
QWidget {{ background-color: {c['background']}; color: {c['text']}; }}
QFrame {{ border: none; }}
QLabel, QToolTip {{ color: {c['text']}; }}
QLabel {{ background: transparent; }}
QFrame#header_frame {{ border: none; }}
QFrame#buttons_frame {{ border: none; border-bottom: 1px solid {c['border']}; }}
QLabel#settingsSubtitle {{ color: {c['muted']}; }}
QPushButton, QToolButton, QPushButton#mark-btn, QPushButton#backToEditor {{
    background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
}}
QPushButton:hover, QToolButton:hover, QPushButton#mark-btn:hover {{
    background-color: {c['hover']}; color: {c['text']}; border: 1px solid {c['accent']};
}}
QPushButton:pressed, QPushButton#mark-btn:pressed {{ background-color: {c['selection']}; }}
QPushButton#settingsButton:checked {{
    background-color: {c['selection']}; color: {c['selected_text']}; border: 1px solid {c['accent']};
}}
QPushButton#close_btn:hover {{ background-color: #c94b55; border-color: #c94b55; }}
QComboBox, QSpinBox, QDoubleSpinBox, QDateTimeEdit, QLineEdit, QTextEdit, QTextBrowser {{
    background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
    selection-background-color: {c['selection']}; selection-color: {c['selected_text']};
}}
QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QDateTimeEdit:hover,
QLineEdit:focus, QTextEdit:focus {{ border: 1px solid {c['accent']}; }}
QComboBox QAbstractItemView {{
    background-color: {c['surface']}; color: {c['text']}; border: 1px solid {c['border']};
    selection-background-color: {c['selection']}; selection-color: {c['selected_text']};
}}
QComboBox QAbstractItemView::item:hover {{ background-color: {c['hover']}; border-color: {c['accent']}; }}
QComboBox::down-arrow, QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QDateTimeEdit::down-arrow {{
    image: url("docviewericons:down-arrow{suffix}.svg");
}}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QDateTimeEdit::up-arrow {{
    image: url("docviewericons:up-arrow{suffix}.svg");
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QDateTimeEdit::up-button, QDateTimeEdit::down-button {{ background-color: {c['hover']}; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover,
QDateTimeEdit::up-button:hover, QDateTimeEdit::down-button:hover {{ background-color: {c['selection']}; }}
QGroupBox {{ color: {c['text']}; border: 1px solid {c['border']}; background: {c['surface']}; }}
QGroupBox::title {{ color: {c['text']}; background: {c['surface']}; }}
QMenu, QToolTip {{ background-color: {c['surface']}; color: {c['text']}; border-color: {c['border']}; }}
QMenu::item:selected {{ background-color: {c['selection']}; color: {c['selected_text']}; }}
QTabWidget::pane {{ background-color: {c['surface']}; border-color: {c['border']}; }}
QTabBar::tab {{ background-color: {c['background']}; color: {c['muted']}; border-color: {c['border']}; }}
QTabBar::tab:hover {{ background-color: {c['hover']}; color: {c['text']}; }}
QTabBar::tab:selected {{
    background-color: {c['surface']}; color: {c['text']};
    border-color: {c['accent']}; border-bottom-color: {c['surface']};
}}
QTabBar::close-button {{ image: url("docviewericons:tab-close{suffix}.svg"); }}
QTabBar::close-button:hover {{ background-color: {c['hover']}; }}
QWidget#tabCloseSlot, QToolButton#tabClose {{ background: transparent; border: none; padding: 0; }}
QToolButton#tabClose {{ qproperty-icon: url("docviewericons:tab-close{suffix}.svg"); }}
QToolButton#tabClose:hover {{ background: {c['hover']}; }}
QSplitter::handle {{ background: {c['border']}; border-color: {c['border']}; }}
QSplitter::handle:hover {{ background: {c['accent']}; }}
QScrollBar:vertical, QScrollBar:horizontal {{ background: {c['background']}; border-color: {c['border']}; }}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {c['border']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ background: {c['hover']}; border-color: {c['border']}; }}
QCheckBox::indicator, QRadioButton::indicator, QAbstractItemView::indicator {{
    background: {c['surface']}; border-color: {c['border']};
}}
QCheckBox::indicator:checked, QCheckBox::indicator:indeterminate,
QAbstractItemView::indicator:checked, QAbstractItemView::indicator:indeterminate {{
    background: {c['accent']}; border-color: {c['accent']};
}}
QListWidget#settingsNavigation::item:selected {{ background: {c['selection']}; color: {c['selected_text']}; border-color: {c['accent']}; }}
QListWidget#settingsNavigation::item:hover {{ background: {c['hover']}; }}
QPushButton#restoreAllShortcuts, QPushButton#restoreShortcut {{ border-color: {c['border']}; }}
QWidget#settingsPage QPushButton:disabled {{ background: {c['surface']}; color: {c['muted']}; border-color: {c['border']}; }}
QLabel#shortcutDefault {{ color: {c['muted']}; }}
QLabel#shortcutError {{ color: {'#a12632' if self.theme_id in ('neutral_light', 'legacy') else '#ffb4b4'}; }}
"""
        if self.theme_id == "legacy":
            stylesheet += LEGACY_STYLE
        return stylesheet

    def _style_widget(self, widget, original=None):
        if original is None:
            original = widget.property("docviewerOriginalStyle")
            if original is None:
                original = widget.styleSheet()
        widget.setProperty("docviewerOriginalStyle", original)
        widget.setStyleSheet(original + self.overrides())

    def style_editor(self, text_edit):
        self._style_widget(text_edit, style_text_edit)

    def apply_to_window(self, window):
        for widget in window.findChildren(QWidget):
            if widget.styleSheet() or widget.property("docviewerOriginalStyle") is not None:
                self._style_widget(widget)
        color = PALETTES[self.theme_id]["text"]
        for name, filename in (
            ("settings_btn", "settings.svg"), ("code_btn", "code-block.svg"),
            ("close_btn", "close-new.svg"), ("minimize_btn", "mini-new.svg"),
            ("maxmize_btn", "maxi-new.svg"), ("heading_btn", "bx-heading.svg"),
            ("bold_btn", "bold.svg"), ("italic_btn", "bx-italic.svg"),
            ("quote_btn", "bxs-quote-right.svg"), ("link_btn", "bx-link.svg"),
            ("unList_btn", "menu.svg"), ("nList_btn", "numbered-list.svg"),
            ("taskList_btn", "bxs-check.svg"),
        ):
            icon = loadSvgIconColored(resource_path("resources/icons_svg/" + filename), color=color)
            getattr(window.ui, name).setIcon(QIcon(icon))

    def preview_html(self, html):
        c = LEGACY_PREVIEW if self.theme_id in ("high_contrast", "legacy") else PALETTES[self.theme_id]
        head, opening, remainder = html.partition("<style>")
        css, closing, body = remainder.partition("</style>")
        if not opening or not closing:
            return html
        # QTextBrowser usa um subconjunto de CSS; altera as regras originais,
        # mantendo o conteúdo do documento fora das substituições.
        for original, replacement in (
            ("#161b22", c["surface"]), ("#E6edf3", c["text"]),
            ("#30363d", c["background"]), ("#eaecef", c["border"]),
            ("#dfe2e5", c["border"]), ("#c6cbd1", c["border"]),
            ("#848d97", c["muted"]), ("#3399FF", c["border"]),
            ("#afb8c133", c["background"]),
        ):
            css = css.replace(original, replacement)
        if self.theme_id == "neutral_light":
            for original, replacement in (
                ("#f92672", "#9c325b"), ("#75715e", "#626960"),
                ("#a6e22e", "#49664b"), ("#66d9ef", "#2d5f73"),
                ("#ae81ff", "#72508f"), ("#fd971f", "#8a5731"),
                ("#f8f8f2", c["text"]), ("#e6db74", "#6e6331"),
            ):
                css = css.replace(original, replacement)
        else:
            css = css.replace("#75715e", "#b6bfca").replace("#f92672", "#ff87b2")
        link, visited = {
            "high_contrast": ("#8dd6ff", "#e2bcff"),
            "neutral_light": ("#134e82", "#643e80"),
            "neutral_dark": ("#9ccfff", "#dfbaff"),
            "legacy": (LEGACY_PREVIEW["link"], LEGACY_PREVIEW["visited"]),
        }[self.theme_id]
        css = f"a {{ color: {link}; text-decoration: underline; }}\na:visited {{ color: {visited}; }}\n" + css
        return head + opening + css + closing + body
