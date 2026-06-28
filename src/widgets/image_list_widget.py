from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget


class ImageListWidget(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._container = QWidget()
        self._layout = QVBoxLayout(self._container)
        self._layout.setAlignment(Qt.AlignTop)
        self._layout.setSpacing(12)
        self._layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setWidget(self._container)
        self.scroll_area.setFrameShape(QScrollArea.NoFrame)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.addWidget(self.scroll_area)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

    def add_thumbnail(self, image_path: Path) -> None:
        if not image_path.exists():
            return

        label = QLabel()
        label.setFixedSize(160, 160)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("border-radius: 12px; background-color: #1f1f1f;")

        pixmap = QPixmap(str(image_path))
        if not pixmap.isNull():
            label.setPixmap(pixmap.scaled(label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

        self._layout.addWidget(label)

    def clear(self) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
