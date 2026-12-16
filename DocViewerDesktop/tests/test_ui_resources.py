"""Verifica os recursos e a renderização dos indicadores com Qt sem janela visível."""

import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET


DESKTOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QFile, Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import (
        QApplication, QCheckBox, QComboBox, QDateTimeEdit, QDoubleSpinBox,
        QSpinBox, QStyle, QStyleOptionButton, QStyleOptionComboBox, QStyleOptionSpinBox,
    )
    from ui.styles import ComboStyles, MiscStyles
    from ui.ui_utils import resource_path
except ImportError:
    QApplication = None


@unittest.skipIf(QApplication is None, "PySide6 não está instalado")
class UiResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.previous_stylesheet = cls.app.styleSheet()
        cls.app.setStyleSheet((DESKTOP / "ui/dark-high-v0.qss").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.app.setStyleSheet(cls.previous_stylesheet)

    def render(self, widget):
        self.addCleanup(widget.deleteLater)
        widget.resize(160, 36)
        widget.show()
        self.app.processEvents()
        return widget.grab().toImage()

    def white_pixels(self, image, rect):
        rect = rect.intersected(image.rect())
        return sum(
            all(channel > 220 for channel in (color.red(), color.green(), color.blue()))
            for x in range(rect.left(), rect.right() + 1)
            for y in range(rect.top(), rect.bottom() + 1)
            for color in (image.pixelColor(x, y),)
        )

    def test_resources_do_not_depend_on_working_directory(self):
        original_directory = os.getcwd()
        with tempfile.TemporaryDirectory(prefix="docviewer icons ") as directory:
            try:
                os.chdir(directory)
                self.assertEqual(Path(resource_path("ui/dark-high-v0.qss")),
                                 DESKTOP / "ui/dark-high-v0.qss")
                self.assertTrue(Path(resource_path("resources/icons_svg/checkmark.svg")).is_file())
            finally:
                os.chdir(original_directory)

    def test_packaged_resources_keep_using_pyinstaller_directory(self):
        with tempfile.TemporaryDirectory(prefix="docviewer bundle ") as directory:
            with patch.object(sys, "_MEIPASS", directory, create=True):
                self.assertEqual(Path(resource_path("resources/icons_svg/checkmark.svg")),
                                 Path(directory) / "resources/icons_svg/checkmark.svg")

    def test_stylesheet_icons_load_through_qt_search_path(self):
        for name in ("up-arrow.svg", "down-arrow.svg", "checkmark.svg", "check-partial.svg"):
            with self.subTest(icon=name):
                path = "docviewericons:" + name
                self.assertTrue(QFile.exists(path))
                self.assertFalse(QPixmap(path).isNull())

    def test_qrc_only_references_existing_files(self):
        for entry in ET.parse(DESKTOP / "resources.qrc").findall(".//file"):
            with self.subTest(resource=entry.text):
                self.assertTrue((DESKTOP / entry.text).is_file())

    def test_checked_and_partial_checkboxes_render_visible_marks(self):
        check = QCheckBox()
        self.render(check)
        option = QStyleOptionButton()
        check.initStyleOption(option)
        rect = check.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, check)
        self.assertEqual(self.white_pixels(check.grab().toImage(), rect), 0)
        for state in (Qt.CheckState.Checked, Qt.CheckState.PartiallyChecked):
            with self.subTest(state=state):
                check.setCheckState(state)
                self.app.processEvents()
                self.assertGreater(self.white_pixels(check.grab().toImage(), rect), 0)

    def test_combobox_arrow_renders_with_local_style(self):
        combo = QComboBox()
        combo.addItems(["Arial", "Courier New"])
        combo.setStyleSheet(ComboStyles.style_utils)
        image = self.render(combo)
        option = QStyleOptionComboBox()
        combo.initStyleOption(option)
        rect = combo.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option,
                                           QStyle.SubControl.SC_ComboBoxArrow, combo)
        self.assertGreater(self.white_pixels(image, rect.adjusted(3, 3, -3, -3)), 0)

    def test_spinbox_arrows_render_with_global_and_local_styles(self):
        for widget_type in (QSpinBox, QDoubleSpinBox, QDateTimeEdit):
            for local_style in (False, True):
                with self.subTest(widget=widget_type.__name__, local_style=local_style):
                    widget = widget_type()
                    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                        widget.setRange(0, 72)
                        widget.setValue(16)
                    if local_style:
                        widget.setStyleSheet(MiscStyles.spin_box)
                    image = self.render(widget)
                    option = QStyleOptionSpinBox()
                    widget.initStyleOption(option)
                    for control in (QStyle.SubControl.SC_SpinBoxUp, QStyle.SubControl.SC_SpinBoxDown):
                        rect = widget.style().subControlRect(QStyle.ComplexControl.CC_SpinBox,
                                                            option, control, widget)
                        self.assertGreater(self.white_pixels(image, rect.adjusted(3, 2, -3, -2)), 0)


if __name__ == "__main__":
    unittest.main()
