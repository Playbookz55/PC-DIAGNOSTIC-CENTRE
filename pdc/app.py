import sys
import threading
import time
from collections import Counter, deque
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QTimer, QSaveFile, QIODevice
from PySide6.QtGui import QIcon, QShortcut
from PySide6.QtWidgets import (QApplication, QComboBox, QFileDialog, QHBoxLayout, QMainWindow,
                               QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from . import collect
from . import VERSION
from .analysis import diagnose, events, missing, report, html_report, pressure
from .evidence import device_key, device_status, explain, incidents
from .widgets import Plot, box, label, style, table

PAGES = ['Dashboard', 'Performance', 'Hardware', 'Crashes', 'Drivers',
         'Storage', 'Startup', 'Smart Diagnosis', 'Reports', 'Settings']
TRACKS = [('cpu', 'CPU', '#168f88'), ('ram', 'Memory', '#5787eb'),
          ('disk', 'Disk I/O', '#a56ce1'), ('network', 'Network', '#e38a35')]


class Worker(QThread):
    update = Signal(str, object)

    def __init__(self, job):
        super().__init__()
        self.job = job
        self.stop = threading.Event()

    def run(self):
        try:
            self.job(self.stop, self.update.emit)
        except Exception:
            self.update.emit('failure', None)


class Monitoring:
    def __init__(self):
        self.interval = 2
        self.minimized = False
        self.performance = False

    def run(self, stop, emit):
        sampler = collect.Monitor()
        next_list = 0
        while not stop.is_set():
            if not self.minimized:
                emit('sample', sampler.sample())
                if self.performance and time.monotonic() >= next_list:
                    emit('processes', collect.attempt(collect.processes))
                    next_list = time.monotonic() + 10
                elif not self.performance:
                    next_list = 0
            else:
                sampler.last = None
            stop.wait(self.interval)


def size(n):
    return f'{n / collect.GIB:.1f} GiB' if n else 'Unavailable'


class Window(QMainWindow):
    def __init__(self, live=True):
        super().__init__()
        self.setWindowTitle('PC Diagnostic Centre')
        self.setWindowIcon(QIcon(str(Path(__file__).with_name('mark.ico'))))
        self.was_maximized = True
        self.resize(1050, 680)
        self.setMinimumSize(790, 550)
        self.monitor_failed = False
        self.history = deque(maxlen=31)
        self.data, self.plots, self.tasks = {}, {}, []
        self.page, self.dark, self.busy = 0, False, False
        self.monitoring = Monitoring()
        self.cached = False
        self.scanner = Worker(lambda stop, emit: collect.scan(stop, emit, self.cached))
        self.watcher = Worker(self.monitoring.run)
        self.scanner.update.connect(self.receive)
        self.watcher.update.connect(self.receive)
        self.scanner.finished.connect(self.scanned)
        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        side = box(layout, role='side', pad=14)
        side.setSpacing(2)
        side.parentWidget().setFixedWidth(211)
        brand = box(side, True, 'row', 4)
        logo = label('', 'brand')
        logo.setPixmap(self.windowIcon().pixmap(39, 39))
        logo.setAlignment(Qt.AlignCenter)
        logo.setFixedSize(39, 39)
        brand.addWidget(logo)
        brand.addWidget(label('Diagnostic\nCentre', 'head'))
        side.addSpacing(6)
        self.buttons = []
        for i, name in enumerate(PAGES):
            button = QPushButton(name)
            button.setObjectName('nav')
            button.setCheckable(True)
            button.setToolTip(['Current activity and most important findings', 'Resource history and process memory',
                               'Components and connected devices', 'Grouped Windows restart records',
                               'Find devices and check error codes', 'Disk capacity, health and sensors',
                               'Programs registered for sign-in', 'Evidence, confidence and next steps',
                               'Preview a privacy-filtered snapshot', 'Monitoring and diagnostic limits'][i])
            button.clicked.connect(lambda checked, n=i: self.show_page(n))
            side.addWidget(button)
            self.buttons.append(button)
        side.addStretch()
        side.addWidget(label('●   Local only   /   Read-only', 'accent'))
        self.theme = QPushButton('Dark theme')
        self.theme.clicked.connect(self.toggle)
        side.addWidget(self.theme)
        self.full = QPushButton('Fullscreen   F11')
        self.full.setToolTip('Toggle fullscreen with F11. Press Escape to return.')
        self.full.clicked.connect(self.toggle_fullscreen)
        side.addWidget(self.full)
        QShortcut(Qt.Key_F11, self, activated=self.toggle_fullscreen)
        QShortcut(Qt.Key_Escape, self, activated=self.leave_fullscreen)
        main = box(layout, role='main', pad=19)
        top = box(main, True, 'top', 0)
        self.title = label('', 'title')
        top.addWidget(self.title)
        top.addStretch()
        self.status = label('Awaiting scan', 'muted')
        top.addWidget(self.status)
        self.action = QPushButton('Quick scan')
        self.action.setObjectName('scan')
        self.action.clicked.connect(self.start)
        top.addWidget(self.action)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        main.addWidget(self.scroll)
        self.setStyleSheet(style(False))
        self.show_page(0)
        if live:
            self.watcher.start()
            self.start()

    def launch(self):
        self.showMaximized()

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.leave_fullscreen()
            return
        self.was_maximized = self.isMaximized()
        self.showFullScreen()
        self.full.setText('Exit fullscreen   Esc')

    def leave_fullscreen(self):
        if self.isFullScreen():
            if self.was_maximized:
                self.showMaximized()
            else:
                self.showNormal()
            self.full.setText('Fullscreen   F11')

    def toggle(self):
        self.dark = not self.dark
        self.theme.setText('Light theme' if self.dark else 'Dark theme')
        self.setStyleSheet(style(self.dark))

    def start(self):
        if self.busy:
            self.scanner.stop.set()
            self.action.setEnabled(False)
            self.status.setText('Cancelling…')
            return
        self.cached = all(self.data.get(k) for k in collect.STATIC)
        self.data = {k: self.data[k] for k in collect.STATIC} if self.cached else {}
        self.busy = True
        self.action.setText('Cancel scan')
        self.status.setText('Scanning…')
        self.scanner.stop.clear()
        self.show_page(self.page)
        self.scanner.start()

    def scanned(self):
        self.busy = False
        state = 'Cancelled' if self.scanner.stop.is_set() else 'Partial' if missing(self.data) else 'Scanned'
        if self.data.get('failed') and state != 'Cancelled':
            state = 'Failed'
        self.data.update(state=state, scanned=datetime.now())
        self.status.setText(state + '  ·  ' + datetime.now().strftime('%H:%M'))
        self.action.setEnabled(True)
        self.action.setText('Quick scan')
        self.show_page(self.page)

    def receive(self, key, value):
        if key == 'sample':
            before = pressure(self.history)
            self.history.append(value)
            if self.page in (0, 7) and (len(self.history) == 1 or before != pressure(self.history)):
                self.show_page(self.page)
            self.refresh()
        elif key == 'processes':
            self.tasks = value
            if self.page == 1:
                self.show_page(1, True)
        elif key == 'failure':
            if self.sender() == self.watcher:
                self.monitor_failed = True
                self.history.clear()
                self.tasks = []
                self.show_page(self.page)
            else:
                self.data['failed'] = True
                self.status.setText('Scan interrupted')
        else:
            self.data[key] = value
            if self.busy and not self.scanner.stop.is_set():
                count = sum(k in self.data for k in collect.SECTIONS)
                self.status.setText(f'Scanning  {count} / {len(collect.SECTIONS)}')
            if key == 'volumes' and self.page == 0:
                self.show_page(0)

    def refresh(self):
        for key, (number, plot) in self.plots.items():
            v = self.history[-1].get(key) if self.history else None
            number.setText(('—' if v is None else f'{v:.0f}%' if key in ('cpu','ram') else f'{v:.2f}'))
            plot.update()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == event.Type.WindowStateChange and hasattr(self, 'monitoring'):
            was = self.monitoring.minimized
            self.monitoring.minimized = self.isMinimized()
            if was and not self.monitoring.minimized:
                self.history.clear()
                self.refresh()

    def closeEvent(self, event):
        for worker in (self.scanner, self.watcher):
            worker.stop.set()
        if any(w.isRunning() for w in (self.scanner, self.watcher)):
            event.ignore()
            self.hide()
            QTimer.singleShot(100, self.close)
        else:
            event.accept()
            QApplication.instance().quit()

    def show_page(self, n, preserve=False):
        offset = self.scroll.verticalScrollBar().value() if preserve else 0
        self.page = n
        self.monitoring.performance = n == 1
        self.title.setText(PAGES[n])
        for i, button in enumerate(self.buttons):
            button.setChecked(i == n)
        self.plots = {}
        body = QWidget()
        column = QVBoxLayout(body)
        column.setContentsMargins(0, 8, 6, 8)
        column.setSpacing(15)
        if self.monitor_failed:
            column.addWidget(label('Live readings stopped. Reopen the app to retry.', 'warn', True))
        if n in (0, 1):
            self.charts(column, n == 1)
        if n in (0, 7):
            self.findings(column)
        if n == 0:
            self.overview(column)
        elif n == 1:
            column.addWidget(label('Disk combines reads and writes. Network combines uploads and downloads. Both scale to the recent peak. High activity alone does not establish a bottleneck.', 'muted', True))
            panel = box(column)
            panel.addWidget(label('Largest processes by working set', 'head'))
            table(panel, ['Application', 'Resident memory'],
                  [(name, f'{rss/1048576:.1f} MiB') for rss, name in self.tasks or []],
                  'Process data unavailable')
        elif n in range(2, 7):
            self.inventory(column, n)
        elif n == 8:
            column.addWidget(label('Snapshot includes scan time, usage, event counts and findings. Names, paths and raw events are omitted. HTML shows the exact source to be saved.', 'muted', True))
            panel = box(column)
            formats = QComboBox()
            formats.addItems(['Plain text', 'HTML source'])
            panel.addWidget(formats)
            preview = QPlainTextEdit()
            preview.setReadOnly(True)
            snapshot = report(self.data, self.history)
            preview.setPlainText(snapshot)
            formats.currentIndexChanged.connect(lambda i: preview.setPlainText(html_report(snapshot) if i else snapshot))
            preview.setMinimumHeight(330)
            panel.addWidget(preview)
            save = QPushButton('Export preview')
            save.setEnabled(not self.busy)
            save.clicked.connect(lambda: self.export(preview.toPlainText(), formats.currentIndex()))
            panel.addWidget(save)
        elif n == 9:
            panel = box(column)
            panel.addWidget(label('PC Diagnostic Centre  ·  ' + VERSION, 'head'))
            panel.addWidget(label('Monitoring interval'))
            timing = QComboBox()
            timing.addItems(['2 seconds', '5 seconds', '10 seconds'])
            timing.setCurrentIndex([2, 5, 10].index(self.monitoring.interval))
            timing.currentIndexChanged.connect(self.set_interval)
            panel.addWidget(timing)
            panel.addWidget(label('Monitoring pauses when minimized. Settings and cached CPU, motherboard and memory data last until you close the app.', 'muted', True))
            panel.addWidget(label('Diagnostic limits', 'head'))
            panel.addWidget(label('Event groups are estimates. Windows storage status and SMART are independent. CPU and GPU temperatures are unavailable. Restricted providers may return no data. No repairs are performed.', 'body', True))
        column.addStretch()
        self.scroll.setWidget(body)
        self.scroll.verticalScrollBar().setValue(offset)
        self.refresh()

    def set_interval(self, i):
        self.monitoring.interval = [2, 5, 10][i]
        self.history.clear()

    def charts(self, column, large):
        column.addWidget(label(f'LIVE ACTIVITY     /     {self.monitoring.interval}s interval     ·     31 samples', 'accent'))
        for i, (key, title, color) in enumerate(TRACKS):
            if i % (2 if large else 4) == 0:
                row = box(column, True, 'row', 0)
            panel = box(row, pad=13)
            row.setStretch(row.count()-1, 1)
            panel.addWidget(label(title + (' · MiB/s' if i >= 2 else ''), 'muted', True))
            value = label('—', 'value')
            panel.addWidget(value)
            plot = Plot(key, color, self.history, large)
            self.plots[key] = value, plot
            panel.addWidget(plot)

    def findings(self, column):
        issues = diagnose(self.data, self.history)
        panel = box(column)
        row = box(panel, True, 'row', 0)
        row.addWidget(label('Diagnostic summary', 'head'))
        row.addStretch()
        if self.page == 0:
            more = QPushButton('View diagnosis  →')
            more.clicked.connect(lambda: self.show_page(7))
            row.addWidget(more)
        if self.page == 0 and len(issues) > 2:
            panel.addWidget(label(f'Showing 2 of {len(issues)} findings', 'muted'))
        if self.busy:
            panel.addWidget(label('Checking devices, storage and the System event log…', 'muted', True))
        elif not issues:
            panel.addWidget(label('No findings in the available data. Check coverage below.', 'body', True))
        for level, confidence, title, tip in issues[:2] if self.page == 0 else issues:
            panel.addWidget(label(f'{level}   /   {title}    ·    {confidence} confidence', 'warn', True))
            panel.addWidget(label(tip, 'body', True))
        if not self.busy and missing(self.data):
            panel.addWidget(label('Unavailable  ·  ' + ', '.join(k.upper() if k in ('cpu', 'gpu', 'smart') else k for k in missing(self.data)), 'muted', True))

    def overview(self, column):
        panel = box(column)
        panel.addWidget(label('System overview', 'head'))
        def first(k, field):
            return (self.data.get(k) or [{}])[0].get(field) or ('Checking…' if self.busy else 'Unavailable')
        for key, value in [('Operating system', self.data.get('os', 'Checking…')),
                           ('Processor', first('cpu','Name')), ('Graphics', first('gpu','Name')),
                           ('Usable RAM', size(self.history[-1].get('total') if self.history else None)),
                           ('Storage', first('drives', 'Model'))]:
            row = box(panel, True, 'row', 0)
            name = label(key, 'muted')
            name.setFixedWidth(135)
            row.addWidget(name)
            row.addWidget(label(value, wrap=True), 1)

    def export(self, text, html=False):
        suffix = '.html' if html else '.txt'
        path, _ = QFileDialog.getSaveFileName(self, 'Save preview', 'PDC-report' + suffix, 'Report (*' + suffix + ')')
        if path:
            try:
                if (not path.lower().endswith(suffix) or ':' in Path(path).name
                        or path.startswith(('\\\\\\\\', '//')) or Path(path).is_symlink()):
                    raise ValueError
                output = QSaveFile(path)
                raw = text.encode('utf8')
                if not output.open(QIODevice.WriteOnly):
                    raise OSError
                if output.write(raw) != len(raw) or not output.commit():
                    output.cancelWriting()
                    raise OSError
                self.status.setText('Report saved')
            except (OSError, ValueError):
                QMessageBox.warning(self, 'Export failed', 'Choose a writable file with the selected extension.')


    def inventory(self, column, n):
        data = self.data

        def section(title, source, headers, fields, items=None, note=None):
            panel = box(column)
            panel.addWidget(label(title, 'head'))
            if note:
                panel.addWidget(label(note, 'muted', True))
            rows = data.get(source)
            empty = 'Checking…' if self.busy else 'Unavailable or access restricted'
            if rows is not None and source in ('startup', 'events'):
                empty = 'No matching entries in the queried records'
            table(panel, headers, items if items is not None else
                  [[r.get(f) for f in fields] for r in rows or []], empty, search=n in (2, 4, 6) and (source in ('devices', 'drivers', 'startup') or len(rows or []) > 1))

        devices = data.get('devices') or []
        if n == 2:
            column.addWidget(label(data.get('os', 'Checking…'), 'accent', True))
            section('Processors', 'cpu', ['Model', 'Cores', 'Threads'],
                    ['Name', 'NumberOfCores', 'NumberOfLogicalProcessors'])
            section('Graphics', 'gpu', ['Model', 'Driver'], ['Name', 'DriverVersion'])
            section('Motherboard', 'board', ['Manufacturer', 'Model'], ['Manufacturer', 'Product'])
            section('Memory modules', 'memory', ['Manufacturer', 'Capacity', 'Configured speed'], [],
                    [(r.get('Manufacturer'), size(r.get('Capacity')), r.get('ConfiguredClockSpeed'))
                     for r in data.get('memory') or []])
            section('Storage hardware', 'drives', ['Model', 'Interface', 'Capacity'], [],
                    [(r.get('Model'), r.get('InterfaceType'), size(r.get('Size'))) for r in data.get('drives') or []])
            section('Present devices', 'devices', ['Name', 'Status'], ['Name', 'Status'],
                    note='CPU and GPU temperatures unavailable. See Storage for disk sensors.')
        if n in (3, 4, 5):
            records = [(r.get('Time'), name, r['Id'], r.get('Code') or '—', r['Provider'])
                       for name, r in events(data)
                       if r['Id'] in {3: (41, 6008, 1001), 4: (219, 4101, 10110, 10111), 5: (7, 51, 153)}[n]]
            if n == 3:
                groups = incidents(events(data))
                section('Incident estimates', 'events', ['Local time', 'Observation', 'Event IDs', 'Stop code and meaning'], [],
                        [(str(g['date'] or 'Unavailable'), 'Confirmed bug check' if g['confirmed'] else 'Unclean shutdown',
                          ', '.join(map(str, g['ids'])), explain(g['code']) if g['confirmed'] else '—') for g in groups],
                        'Different record types within two minutes are grouped if codes agree. Delayed or missing records can split incidents. Nearby restarts can merge.')
                column.addWidget(label('Unexpected shutdowns can follow power loss or a freeze. A bug check confirms a Windows stop error. Several records can describe one incident. The cause remains unknown.', 'body', True))
            if n == 4:
                links = Counter(device_key(e) for _, e in events(data) if e['Id'] == 219 and device_key(e))
                by_id = {device_key(r): r for r in data.get('drivers') or [] if r.get('DeviceID')}
                rows = []
                for r in sorted(devices, key=lambda r: r.get('ConfigManagerErrorCode') or 0, reverse=True):
                    code = r.get('ConfigManagerErrorCode')
                    driver = by_id.get(device_key(r), {})
                    matches = links[device_key(r)]
                    rows.append((r.get('Name'), code, device_status(code), driver.get('DriverVersion'), matches if data.get('events') is not None else None))
                section('Device status', 'devices', ['Device', 'Code', 'Meaning', 'Version', 'Matched 219 records'], [], rows,
                        'Check nonzero codes in Device Manager. Only exact device IDs match event 219. A match does not prove a crash cause. Check compatibility with the manufacturer.')
                section('Installed drivers', 'drivers', ['Device', 'Provider', 'Version'],
                        ['DeviceName', 'DriverProviderName', 'DriverVersion'])
            if n == 5:
                section('Fixed volumes', 'volumes', ['Volume', 'Size', 'Used', 'Free'], [],
                        [(r['path'], size(r['total']), f"{r['used']}%" if r['used'] is not None else None,
                          f"{r['total']*(100-r['used'])/100/collect.GIB:.1f} GiB" if r['total'] else None)
                         for r in data.get('volumes') or []])
                section('Physical disks', 'disks', ['Model', 'Size', 'Windows health'], [],
                        [(r.get('FriendlyName'), size(r.get('Size')),
                          {0:'Healthy', 1:'Warning', 2:'Unhealthy'}.get(r.get('HealthStatus'), 'Unknown'))
                         for r in data.get('disks') or []])
                section('Disk temperature', 'temperatures', ['Model', 'Temperature'], [],
                        [(r.get('Model'), str(r['Temperature']) + ' °C' if r.get('Temperature') else None)
                         for r in data.get('temperatures') or []],
                        'Windows storage reliability counters. Missing or unsupported readings remain unavailable.')
                section('SMART failure prediction', 'smart', ['Sensor', 'Reading'], [],
                        [(i, {True:'Failure predicted', False:'No prediction of failure'}.get(r.get('PredictFailure')))
                         for i, r in enumerate(data.get('smart') or [], 1)],
                        'Sensors may be unsupported. Sensor order does not identify a physical disk.')
            section('System event log', 'events', ['Local time', 'Event', 'ID', 'Stop code (decimal)', 'Provider'],
                    [], records, 'Last 30 days  ·  Up to 300 candidate records across all categories. Match time and ID in Event Viewer → Windows Logs → System.')
        if n == 6:
            section('Startup entries', 'startup', ['Name', 'Executable', 'Company metadata'],
                    ['Name', 'Executable', 'Publisher'],
                    note='Starting many apps can slow sign-in, especially on a hard drive. These registrations do not establish enabled status or measured impact. Company names are unverified file metadata.')


def main():
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('PDC.Desktop')
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    window = Window()
    window.launch()
    return app.exec()
