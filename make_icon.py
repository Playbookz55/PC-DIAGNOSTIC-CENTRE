"""Build the native multi-resolution icon from the PDC vector mark."""
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

svg = QSvgRenderer('pdc/mark.svg')
assert svg.isValid()
sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
header = struct.pack('<HHH', 0, 1, len(sizes))
images = bytearray()
for size in sizes:
    image = QImage(size, size, QImage.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    svg.render(painter)
    painter.end()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    if not image.save(buf, 'PNG'):
        raise RuntimeError('PNG encoding failed')
    data = bytes(buf.data())
    header += struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32,
                          len(data), 6 + len(sizes) * 16 + len(images))
    images.extend(data)
Path('pdc/mark.ico').write_bytes(header + images)
