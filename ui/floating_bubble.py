"""Floating bubble shown while the main window is minimized."""

from PySide6.QtCore import QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QLabel, QWidget

from config.settings import WINDOW


class FloatingBubble(QWidget):
    """A small always-on-top circle. Drag to move it, click to restore the app."""

    restore_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool  # Tool windows do not get a taskbar button.
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("StudyMate AI: click to open")

        size = WINDOW.bubble_size
        self.setFixedSize(size, size)

        self._label = QLabel("S", self)
        self._label.setGeometry(0, 0, size, size)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setStyleSheet(
            "color: white; font-size: 23px; font-weight: bold; background: transparent;"
        )
        # Let all mouse events pass through the label to the bubble itself.
        self._label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._press_global: QPoint | None = None
        self._offset = QPoint()
        self._dragging = False

    def place_in_corner(self, available: QRect) -> None:
        margin = WINDOW.bubble_edge_margin
        x = available.right() - self.width() - margin
        y = available.bottom() - self.height() - margin
        self.move(x, y)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#2563EB"))
        painter.drawEllipse(self.rect())
        painter.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_global = event.globalPosition().toPoint()
            self._offset = self._press_global - self.frameGeometry().topLeft()
            self._dragging = False
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_global is None:
            return
        current = event.globalPosition().toPoint()
        if not self._dragging:
            if (current - self._press_global).manhattanLength() < WINDOW.drag_threshold:
                return
            self._dragging = True
        self.move(current - self._offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._press_global is not None:
            was_dragging = self._dragging
            self._press_global = None
            self._dragging = False
            if not was_dragging:
                self.restore_requested.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)
