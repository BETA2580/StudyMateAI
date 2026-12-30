"""Edge and corner resizing for a frameless window.

Why an application-level filter: the title bar, text boxes and container all
sit on top of the window border and receive mouse events first. A filter
installed on QApplication sees each event before the widget that owns it, so
edge detection works no matter which child is under the cursor. The window
itself would never see those events.

Resizing is handed to Windows with QWindow.startSystemResize, so the native
resize behaviour (smooth motion, snapping) is kept.
"""

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QWidget

from config.settings import WINDOW
from ui.hit_test import ResizeEdge, cursor_for_edges, resize_edges

_CURSOR_SHAPES = {
    "horizontal": Qt.CursorShape.SizeHorCursor,
    "vertical": Qt.CursorShape.SizeVerCursor,
    "diag_nwse": Qt.CursorShape.SizeFDiagCursor,
    "diag_nesw": Qt.CursorShape.SizeBDiagCursor,
}


def _to_qt_edges(edges: ResizeEdge) -> Qt.Edge:
    qt_edges = Qt.Edge(0)
    if ResizeEdge.LEFT in edges:
        qt_edges |= Qt.Edge.LeftEdge
    if ResizeEdge.RIGHT in edges:
        qt_edges |= Qt.Edge.RightEdge
    if ResizeEdge.TOP in edges:
        qt_edges |= Qt.Edge.TopEdge
    if ResizeEdge.BOTTOM in edges:
        qt_edges |= Qt.Edge.BottomEdge
    return qt_edges


class EdgeResizeFilter(QObject):
    """Makes one top-level window resizable from its borders and corners.

    Requirement: call this after all child widgets of the window are created,
    so that mouse tracking is enabled on every one of them.
    """

    def __init__(self, window: QWidget):
        super().__init__(window)
        self._window = window
        self._cursor_key: str | None = None

        # Hover moves are only delivered to widgets that track the mouse.
        window.setMouseTracking(True)
        for widget in window.findChildren(QWidget):
            widget.setMouseTracking(True)

        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, event):
        if not isinstance(obj, QWidget) or obj.window() is not self._window:
            return False

        event_type = event.type()
        if event_type == QEvent.Type.MouseMove:
            self._update_cursor(event)
        elif event_type == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                edges = self._edges_at(event)
                handle = self._window.windowHandle()
                if edges and handle is not None:
                    handle.startSystemResize(_to_qt_edges(edges))
                    return True
        elif event_type == QEvent.Type.Leave and obj is self._window:
            self.reset_cursor()
        return False

    def reset_cursor(self) -> None:
        """Remove the resize cursor, if one is currently applied."""
        if self._cursor_key is not None:
            QApplication.restoreOverrideCursor()
            self._cursor_key = None

    def _edges_at(self, event) -> ResizeEdge:
        window = self._window
        if not window.isVisible() or window.isMaximized() or window.isFullScreen():
            return ResizeEdge.NONE
        local = window.mapFromGlobal(event.globalPosition().toPoint())
        rect = window.rect()
        if not rect.contains(local):
            return ResizeEdge.NONE
        return resize_edges(local.x(), local.y(), rect.width(), rect.height(),
                            WINDOW.resize_margin)

    def _update_cursor(self, event) -> None:
        key = cursor_for_edges(self._edges_at(event))
        if key == self._cursor_key:
            return
        if key is None:
            self.reset_cursor()
            return
        shape = QCursor(_CURSOR_SHAPES[key])
        if self._cursor_key is None:
            QApplication.setOverrideCursor(shape)
        else:
            QApplication.changeOverrideCursor(shape)
        self._cursor_key = key
