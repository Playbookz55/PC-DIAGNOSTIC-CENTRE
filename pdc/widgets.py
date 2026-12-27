from html import escape

from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QPainterPath, QLinearGradient
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QLabel,
                               QComboBox, QLineEdit, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)


def label(text, role='body', wrap=False):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(str(text))
    w.setObjectName(role)
    w.setWordWrap(wrap)
    w.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return w


def box(parent, horizontal=False, role='card', pad=18):
    frame = QFrame()
    frame.setObjectName(role)
    layout = (QHBoxLayout if horizontal else QVBoxLayout)(frame)
    layout.setContentsMargins(pad, pad, pad, pad)
    layout.setSpacing(10)
    parent.addWidget(frame)
    return layout


class Cell(QTableWidgetItem):
    def __lt__(self, other):
        try:
            return float(self.text().split()[0].rstrip('%')) < float(other.text().split()[0].rstrip('%'))
        except (ValueError, IndexError):
            return self.text().casefold() < other.text().casefold()


def table(parent, headers, rows, empty='No entries returned', limit=10, search=False):
    if not rows:
        parent.addWidget(label(empty, 'muted', True))
        return
    if search:
        bar = box(parent, True, 'filters', 0)
        query = QLineEdit()
        query.setPlaceholderText('Search all columns')
        query.setClearButtonEnabled(True)
        query.setAccessibleName('Search ' + headers[0])
        bar.addWidget(query, 1)
        mode = QComboBox() if 'Code' in headers else None
        if mode is not None:
            mode.addItems(['All devices', 'Needs attention', 'Disabled', 'No error', 'Unknown'])
            bar.addWidget(mode)
        count = label(str(len(rows)), 'muted')
        bar.addWidget(count)
    grid = QTableWidget(len(rows), len(headers))
    grid.setHorizontalHeaderLabels(headers)
    grid.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    grid.verticalHeader().hide()
    grid.setEditTriggers(QAbstractItemView.NoEditTriggers)
    grid.setSelectionBehavior(QAbstractItemView.SelectRows)
    grid.setShowGrid(False)
    grid.setAlternatingRowColors(True)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            text = 'Unavailable' if value is None or value == '' else str(value)
            item = Cell(text)
            item.setToolTip('<qt>' + escape(text) + '</qt>')
            grid.setItem(i, j, item)
    grid.resizeColumnsToContents()
    for j in range(len(headers)):
        grid.setColumnWidth(j, min(440, max(100, grid.columnWidth(j) + 32)))
    grid.horizontalHeader().setStretchLastSection(True)
    grid.setFixedHeight(58 + min(len(rows), limit) * grid.verticalHeader().defaultSectionSize())
    grid.horizontalHeader().setSortIndicator(-1, Qt.AscendingOrder)
    grid.horizontalHeader().setToolTip('Click a column heading to sort. Drag its edge to resize.')
    grid.setSortingEnabled(True)
    if search:
        def apply_filter():
            needle = query.text().strip().casefold()
            visible = 0
            for i in range(grid.rowCount()):
                show = any(needle in grid.item(i, j).text().casefold() for j in range(grid.columnCount()))
                if 'Code' in headers:
                    code = grid.item(i, headers.index('Code')).text()
                    show &= [True, code not in ('0', '22', '45', 'Unavailable'),
                             code == '22', code == '0', code == 'Unavailable'][mode.currentIndex()]
                grid.setRowHidden(i, not show)
                visible += int(show)
            count.setText(f'{visible} / {len(rows)}')
        query.textChanged.connect(apply_filter)
        if 'Code' in headers:
            mode.currentIndexChanged.connect(apply_filter)
    parent.addWidget(grid)
    return grid


class Plot(QWidget):
    def __init__(self, key, color, history, large):
        super().__init__()
        self.key, self.color, self.history = key, color, history
        self.setFixedHeight(82 if large else 40)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        color = QColor(self.color)
        w, h = self.width(), self.height() - 4
        values = [row.get(self.key) for row in self.history]
        scale = 100 if self.key in ('cpu', 'ram') else max([.01] + [v or 0 for v in values])
        faint = QColor(color)
        faint.setAlpha(50)
        painter.setPen(QPen(faint, 1))
        painter.drawLine(0, h, w, h)
        fill = QLinearGradient(0, 0, 0, h)
        fill.setColorAt(0, faint)
        fill.setColorAt(1, Qt.transparent)
        path = None
        for i, v in enumerate(values + [None]):
            if v is None:
                if path is not None:
                    painter.setPen(QPen(color, 2))
                    painter.drawPath(path)
                    path.lineTo(x, h)
                    path.lineTo(start, h)
                    painter.fillPath(path, fill)
                path = None
                continue
            x = w * (1 - (len(values) - 1 - i) / (self.history.maxlen - 1))
            y = h - v / scale * (h - 2)
            if path is None:
                start = x
                path = QPainterPath(QPointF(x, y))
            else:
                path.lineTo(x, y)
            painter.setPen(QPen(color, 3))
            painter.drawPoint(QPointF(x, y))
        painter.end()


def style(dark):
    bg, card, fg, sub, border, tint, accent = (
        ('#101721', '#192332', '#f2f6ff', '#a6b6ca', '#2b394c', '#223950', '#79dcce')
        if dark else ('#f3f6fb', '#ffffff', '#12253e', '#52667e', '#dce5ef', '#e2f4f1', '#00796e'))
    return f"""
    QWidget {{font-family:'Segoe UI'; font-size:14px; color:{fg}; background:transparent;}}
    #root,QScrollArea,QScrollArea>QWidget>QWidget {{background:{bg}; border:none;}}
    #side {{background:{card}; border-right:1px solid {border};}}
    #card {{background:{card}; border:1px solid {border}; border-radius:15px;}}
    #title {{font-size:29px;font-weight:700;}}
    #value {{font-size:24px;font-weight:600;}}
    #head {{font-size:17px;font-weight:600;}}
    #muted {{color:{sub};font-size:13px;}}
    #accent {{color:{accent};font-weight:600;font-size:13px;}}
    #warn {{color:{'#ffc277' if dark else '#99500b'};font-weight:bold;}}
    QLineEdit,QComboBox {{background:{bg};border:1px solid {border};border-radius:6px;padding:6px;}}
    QComboBox QAbstractItemView {{background:{card};color:{fg};}}
    QPushButton {{border:1px solid {border};padding:9px 14px;border-radius:9px;background:{card};font-weight:600;}}
    QPushButton#nav {{text-align:left;border:none;padding:7px 12px;color:{sub};}}
    QPushButton:hover,QPushButton#nav:hover,QPushButton#nav:checked {{background:{tint};color:{accent};}}
    QPushButton#nav:checked {{border-left:4px solid {accent};font-weight:700;}}
    QPushButton#scan,#logo {{background:#087e73;color:white;border-radius:9px;font-weight:bold;}}
    #logo {{font-size:16px;}}
    QPushButton#scan:hover {{background:#00645c;}}
    QPushButton:focus {{border:1px solid {accent};}}
    QPushButton:disabled {{color:{sub};}}
    QTableWidget,QPlainTextEdit {{background:{card}; alternate-background-color:{bg}; border:0;selection-background-color:#087e73;selection-color:white;}}
    QHeaderView::section {{background:{bg};color:{sub};border:none;padding:7px;text-align:left;}}
    QScrollBar {{background:{bg};}}
    QScrollBar::handle {{background:{sub};border-radius:5px;min-height:24px;min-width:24px;}}
    QToolTip {{background:{card};color:{fg};padding:6px;}}
    """
