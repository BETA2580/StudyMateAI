"""Offscreen smoke tests for the windows and the controller."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from app.application import StudyMateApplication
from config.settings import WINDOW
from ui.main_window import MainWindow

_app = QApplication.instance() or QApplication([])


class MainWindowTests(unittest.TestCase):
    def setUp(self):
        self.window = MainWindow()
        self.window.show()
        _app.processEvents()

    def tearDown(self):
        self.window.close()

    def test_minimum_size_and_flags(self):
        self.assertEqual(self.window.minimumWidth(), WINDOW.min_width)
        self.assertEqual(self.window.minimumHeight(), WINDOW.min_height)
        self.assertTrue(self.window.windowFlags() & Qt.WindowType.FramelessWindowHint)
        self.assertTrue(self.window.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)

    def test_status_and_loading_states(self):
        self.window.show_status("Boom", is_error=True)
        self.assertTrue(self.window.status_label.isVisible())
        self.assertTrue(self.window.status_label.property("error"))
        self.window.set_loading(True)
        self.assertTrue(self.window.loading_bar.isVisible())
        self.window.set_loading(False)
        self.assertFalse(self.window.loading_bar.isVisible())

    def test_clear_resets_fields(self):
        self.window.set_selected_text("abc")
        self.window.set_explanation("xyz")
        self.window.clear()
        self.assertEqual(self.window.input_text.toPlainText(), "")
        self.assertEqual(self.window.output_text.toPlainText(), "")

    def test_maximize_toggle_updates_state(self):
        self.window.toggle_maximize()
        _app.processEvents()
        self.assertTrue(self.window.isMaximized())
        self.window.toggle_maximize()
        _app.processEvents()
        self.assertFalse(self.window.isMaximized())

    def test_resize_cursor_applies_on_border_and_clears_inside(self):
        filt = self.window._resize_filter
        rect = self.window.rect()

        def move_to(local_x, local_y):
            local = self.window.mapToGlobal(
                self.window.rect().topLeft()
            )
            pos = QPointF(local_x, local_y)
            global_pos = QPointF(local.x() + local_x, local.y() + local_y)
            event = QMouseEvent(
                QEvent.Type.MouseMove, pos, global_pos,
                Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
            )
            filt.eventFilter(self.window, event)

        move_to(1, rect.height() // 2)
        self.assertEqual(filt._cursor_key, "horizontal")
        move_to(rect.width() // 2, rect.height() // 2)
        self.assertIsNone(filt._cursor_key)


class ApplicationControllerTests(unittest.TestCase):
    def test_start_on_non_windows_shows_clear_message(self):
        import sys
        controller = StudyMateApplication()
        controller.start()
        _app.processEvents()
        if sys.platform != "win32":
            self.assertIn("Windows", controller.window.status_label.text())
            self.assertTrue(controller.window.status_label.property("error"))
        controller.shutdown()
        controller.window.close()
        controller.bubble.close()


if __name__ == "__main__":
    unittest.main()
