import struct
import unittest
from pathlib import Path

from PySide6.QtTest import QTest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from pdc.app import Window
from pdc.analysis import report
from pdc.evidence import explain


class Candidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_resources(self):
        folder = Path(__file__).resolve().parents[1] / 'pdc'
        ico = (folder / 'mark.ico').read_bytes()
        self.assertEqual(struct.unpack_from('<HHH', ico), (0, 1, 9))
        for i in range(9):
            size, offset = struct.unpack_from('<II', ico, 14 + 16 * i)
            self.assertEqual(len(ico[offset:offset + size]), size)
            self.assertEqual(ico[offset + 1:offset + 4], b'PNG')
        self.assertIn('Get-WinEvent', (folder / 'windows.ps1').read_text())

    def test_fullscreen_roundtrip(self):
        w = Window(live=False)
        w.launch()
        QTest.qWait(200)
        self.assertTrue(w.isMaximized())
        self.assertFalse(w.windowIcon().isNull())
        self.assertFalse(w.windowFlags() & Qt.FramelessWindowHint)
        w.full.click()
        self.assertTrue(w.isFullScreen())
        QTest.qWait(200)
        w.leave_fullscreen()
        QTest.qWait(200)
        self.assertTrue(w.isMaximized())
        w.showNormal()
        w.resize(800, 580)
        QTest.qWait(200)
        original = w.size()
        w.toggle_fullscreen()
        QTest.qWait(200)
        w.show_page(4)
        w.toggle_fullscreen()
        QTest.qWait(200)
        self.assertFalse(w.isMaximized() or w.isFullScreen())
        self.assertEqual(w.size(), original)
        self.assertEqual(w.page, 4)
        self.assertTrue(w.full.isVisible())
        w.hide()
        w.deleteLater()

    def test_hostile_code_and_unknown_stop(self):
        event = dict(Id=41, Provider='Microsoft-Windows-Kernel-Power', Code='<private>')
        self.assertNotIn('private', report(dict(events=[event]), []))
        self.assertIn('power transition', explain(159))
        self.assertIn('Reference', explain(0xFFFFFF))
