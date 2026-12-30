"""Integration tests for the capture state machine.

Windows input functions are replaced with fakes, so these tests run on any
OS. The fake send_ctrl_c simulates the target app changing the clipboard.
"""

import os
import time
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QByteArray, QMimeData
from PySide6.QtWidgets import QApplication

from services import win32_api
from services.capture_logic import CaptureOutcome
from services.clipboard_service import ClipboardCaptureService

_app = QApplication.instance() or QApplication([])


def run_capture(service: ClipboardCaptureService, timeout_s: float = 5.0):
    results = []
    service.capture_finished.connect(results.append)
    assert service.start()
    deadline = time.monotonic() + timeout_s
    while not results and time.monotonic() < deadline:
        _app.processEvents()
        time.sleep(0.005)
    return results[0] if results else None


class ClipboardServiceTests(unittest.TestCase):
    def setUp(self):
        self.service = ClipboardCaptureService()
        self.clipboard = QApplication.clipboard()
        self.clipboard.setText("ORIGINAL USER CLIPBOARD")

    def _patch(self, copy_effect=None, alt_down=False, copy_error=None):
        def fake_copy():
            if copy_error:
                raise copy_error
            if copy_effect:
                copy_effect(self.clipboard)

        patches = [
            mock.patch.object(win32_api, "is_key_down", return_value=alt_down),
            mock.patch.object(win32_api, "send_ctrl_c", side_effect=fake_copy),
        ]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_success_returns_selected_text_and_restores_clipboard(self):
        self._patch(copy_effect=lambda cb: cb.setText("Hello world"))
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.SUCCESS)
        self.assertEqual(result.text, "Hello world")
        self.assertEqual(self.clipboard.text(), "ORIGINAL USER CLIPBOARD")

    def test_no_copy_reports_no_selection_and_restores_clipboard(self):
        self._patch(copy_effect=None)
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.NO_SELECTION)
        self.assertEqual(self.clipboard.text(), "ORIGINAL USER CLIPBOARD")

    def test_image_copy_is_no_selection(self):
        self._patch(copy_effect=lambda cb: cb.clear())
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.NO_SELECTION)

    def test_alt_still_held_aborts_without_sending_copy(self):
        self._patch(alt_down=True)
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.ALT_STILL_HELD)
        win32_api.send_ctrl_c.assert_not_called()
        self.assertEqual(self.clipboard.text(), "ORIGINAL USER CLIPBOARD")

    def test_blocked_input_is_reported(self):
        self._patch(copy_error=win32_api.InputBlockedError("blocked"))
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.INPUT_BLOCKED)
        self.assertEqual(self.clipboard.text(), "ORIGINAL USER CLIPBOARD")

    def test_rich_clipboard_formats_are_restored(self):
        mime = QMimeData()
        mime.setData("text/plain", QByteArray(b"plain original"))
        mime.setData("application/x-studymate-test", QByteArray(b"\x01\x02\x03"))
        self.clipboard.setMimeData(mime)

        self._patch(copy_effect=lambda cb: cb.setText("Selected"))
        result = run_capture(self.service)
        self.assertEqual(result.outcome, CaptureOutcome.SUCCESS)

        restored = self.clipboard.mimeData()
        self.assertEqual(bytes(restored.data("application/x-studymate-test")), b"\x01\x02\x03")
        self.assertEqual(bytes(restored.data("text/plain")), b"plain original")

    def test_second_start_while_busy_is_ignored(self):
        self._patch(copy_effect=lambda cb: cb.setText("x"))
        self.assertTrue(self.service.start())
        self.assertFalse(self.service.start())
        # Let the first capture finish so the test does not leak a running timer.
        deadline = time.monotonic() + 5
        while self.service.is_busy and time.monotonic() < deadline:
            _app.processEvents()
            time.sleep(0.005)
        self.assertFalse(self.service.is_busy)


if __name__ == "__main__":
    unittest.main()
