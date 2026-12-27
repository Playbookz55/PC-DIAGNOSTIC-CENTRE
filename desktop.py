"""Windowed PyInstaller entry point with a bounded, read-only smoke check."""
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from pdc.app import PAGES, Window, main


def smoke_check():
    app = QApplication([])
    app.setStyle('Fusion')
    window = Window(live=False)
    window.launch()
    result = 1

    def finish():
        nonlocal result
        if (window.data.get('cpu') and window.data.get('devices')
                and window.data.get('events') is not None and window.history
                and window.data.get('state') in ('Partial', 'Scanned')):
            for index in range(len(PAGES)):
                window.show_page(index)
            if window.isMaximized() and not window.windowIcon().isNull():
                window.full.click()
                if window.isFullScreen():
                    window.leave_fullscreen()
                    window.showNormal()
                    window.toggle_fullscreen()
                    window.toggle_fullscreen()
                    if not window.isFullScreen() and not window.isMaximized():
                        result = 0
        window.close()

    window.scanner.finished.connect(finish)
    window.watcher.start()
    window.start()
    QTimer.singleShot(90000, window.close)
    app.exec()
    return result


if __name__ == '__main__':
    raise SystemExit(smoke_check() if sys.argv[1:] == ['--smoke-check'] else main())
