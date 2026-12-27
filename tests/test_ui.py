import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

if os.name != 'nt':
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QLineEdit, QPlainTextEdit,
                               QTableWidget)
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

    def test_filter_sort_and_driver_match(self):
        w = self.window
        w.data = dict(devices=[dict(Name='Fixture A', ConfigManagerErrorCode=28, DeviceID='fixture'),
                               dict(Name='Fixture B', ConfigManagerErrorCode=0),
                               dict(Name='Fixture C', ConfigManagerErrorCode=22)],
                      events=[dict(Id=219, Provider='Microsoft-Windows-Kernel-PnP', DeviceID='FIXTURE')])
        w.show_page(4)
        page = w.scroll.widget()
        grid = page.findChild(QTableWidget)
        search = page.findChild(QLineEdit)
        mode = page.findChild(QComboBox)
        grid.sortItems(1, Qt.AscendingOrder)
        self.assertEqual(grid.item(0, 1).text(), '0')
        mode.setCurrentIndex(1)
        self.assertEqual([grid.isRowHidden(i) for i in range(3)], [True, True, False])
        self.assertEqual(grid.item(2, 4).text(), '1')
        search.setText('fixture b')
        self.assertTrue(all(grid.isRowHidden(i) for i in range(3)))
        mode.setCurrentIndex(0)
        self.assertFalse(grid.isRowHidden(0))

    def test_html_export_and_retry(self):
        w = self.window
        w.data = {}
        w.show_page(8)
        page = w.scroll.widget()
        page.findChild(QComboBox).setCurrentIndex(1)
        preview = page.findChild(QPlainTextEdit).toPlainText()
        self.assertTrue(preview.startswith('<!doctype html>'))
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'test.html'
            with patch('pdc.app.QFileDialog.getSaveFileName', side_effect=[(str(out.with_suffix('.exe')), ''), (str(out), '')]), patch('pdc.app.QMessageBox.warning') as error:
                w.export(preview, True)
                error.assert_called_once()
                self.assertFalse(out.with_suffix('.exe').exists())
                w.export(preview, True)
            self.assertEqual(preview.encode(), out.read_bytes())

    def test_repeated_scan_and_recovery(self):
        w = Window(live=False)
        calls = []

        def fixture(stop, emit, cached):
            calls.append(cached)
            if len(calls) == 1:
                stop.wait(2)
            elif len(calls) == 2:
                raise OSError('simulated provider failure')
            else:
                for k in ('cpu', 'board', 'memory'):
                    emit(k, [dict(Name='Fixture')])

        with patch('pdc.collect.scan', fixture):
            for i, expected in enumerate(('Cancelled', 'Failed', 'Partial', 'Partial')):
                w.start()
                if i == 0:
                    w.start()
                    self.assertTrue(w.scanner.stop.is_set())
                self.assertTrue(w.scanner.wait(4000))
                self.app.processEvents()
                self.assertFalse(w.busy)
                self.assertEqual(w.data['state'], expected)
        self.assertEqual(calls, [False, False, False, True])
        self.assertFalse(w.scanner.isRunning())
        w.deleteLater()

    def test_monitor_history_and_theme(self):
        w = self.window
        old = w.styleSheet()
        w.toggle()
        self.assertNotEqual(old, w.styleSheet())
        w.show_page(9)
        w.scroll.widget().findChild(QComboBox).setCurrentIndex(2)
        self.assertEqual(w.monitoring.interval, 10)
        for i in range(50):
            w.receive('sample', {'cpu': i})
        self.assertEqual(len(w.history), 31)
        self.assertEqual(w.history[0]['cpu'], 19)
