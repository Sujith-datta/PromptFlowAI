"""Lay out Qt captures for side-by-side design QA."""

from PySide6.QtGui import QImage, QPainter
from PySide6.QtCore import QRect, Qt

for key, items, n, w in [
    ("views", [f"{theme}{i}" for i in range(7) for theme in ("Dark", "Light")], 2, 510),
    ("wizard", ["welcome", *["setup" + str(i) for i in range(1, 10)]], 2, 430),
]:
    h = round(w * 796 / 1140)
    sheet = QImage(w * n, h * len(items) // n, QImage.Format_ARGB32)
    sheet.fill(Qt.black)
    painter = QPainter(sheet)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    for index, name in enumerate(items):
        painter.drawImage(
            QRect(index % n * w, index // n * h, w - 2, h - 2),
            QImage(".build/" + name + ".png"),
        )
    painter.end()
    sheet.save(".build/" + key + ".png")
