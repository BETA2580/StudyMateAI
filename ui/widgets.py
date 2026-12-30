"""Reusable custom widgets."""

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from config.settings import WINDOW


class TitleBar(QWidget):
    """Custom title bar for the frameless main window.

    Dragging uses the native system move (QWindow.startSystemMove), so
    Windows handles snapping and smooth motion. The move only starts after the
    mouse travels WINDOW.drag_threshold pixels, so a plain click or double-click
    is never turned into a drag.
    """

    minimize_requested = Signal()
    maximize_requested = Signal()
    close_requested = Signal()

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setFixedHeight(WINDOW.title_bar_height)
        self._press_pos: QPoint | None = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 6, 0)
        layout.setSpacing(4)

        self._title = QLabel(title)
        self._title.setObjectName("titleLabel")
        layout.addWidget(self._title)
        layout.addStretch(1)

        self.minimize_button = self._make_button("—", "windowButton")
        self.maximize_button = self._make_button("□", "windowButton")
        self.close_button = self._make_button("×", "closeButton")

        self.minimize_button.clicked.connect(lambda: self.minimize_requested.emit())
        self.maximize_button.clicked.connect(lambda: self.maximize_requested.emit())
        self.close_button.clicked.connect(lambda: self.close_requested.emit())

        for button in (self.minimize_button, self.maximize_button, self.close_button):
            layout.addWidget(button)

    @staticmethod
    def _make_button(text: str, object_name: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(object_name)
        button.setFixedSize(34, 28)
        button.setCursor(Qt.CursorShape.ArrowCursor)
        return button

    def set_maximized(self, maximized: bool) -> None:
        self.maximize_button.setText("❐" if maximized else "□")

    # ------------------------------------------------------------------
    # Dragging
    # ------------------------------------------------------------------

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_pos is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            super().mouseMoveEvent(event)
            return

        moved = (event.position().toPoint() - self._press_pos).manhattanLength()
        if moved < WINDOW.drag_threshold:
            return

        self._press_pos = None
        window = self.window()
        if window.isMaximized():
            return
        handle = window.windowHandle()
        if handle is not None:
            handle.startSystemMove()
        event.accept()

    def mouseReleaseEvent(self, event):
        self._press_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = None
            self.maximize_requested.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)
