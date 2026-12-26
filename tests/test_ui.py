import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if os.name != 'nt':
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPlainTextEdit
from pdc.app import Window, PAGES


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.window = Window(live=False)
        cls.window.setAttribute(Qt.WA_DontShowOnScreen)

    def test_pages(self):
        w = self.window
        w.data = dict(devices=[dict(Name='<b>Fixture</b>', ConfigManagerErrorCode=28)],
                      events=[dict(Id=4101, Provider='Display')], startup=[],
                      smart=[dict(PredictFailure=False)], volumes=[dict(path='fixture', total=1024, used=91)])
        w.history.extend([dict(cpu=5, disk=0, network=7, ram=42)] * 10)
        w.resize(800, 580)
        w.show()
        for _ in range(2):
            w.toggle()
            for i, name in enumerate(PAGES):
                w.show_page(i)
                self.app.processEvents()
                self.assertEqual(w.title.text(), name)
                self.assertFalse(w.grab().isNull())
                self.assertLessEqual(w.scroll.widget().width(), w.scroll.viewport().width(), name)

    def test_preview(self):
        w = self.window
        w.data = {'startup': [dict(Name='PRIVATE_FIXTURE')]}
        w.show_page(8)
        preview = w.findChild(QPlainTextEdit).toPlainText()
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / 'summary.txt'
            with patch('pdc.app.QFileDialog.getSaveFileName', return_value=(str(target), '')):
                w.export(preview)
            self.assertEqual(target.read_text(encoding='utf8'), preview)
            self.assertNotIn('PRIVATE_FIXTURE', preview)
