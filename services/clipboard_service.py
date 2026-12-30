"""Captures the text the user selected in another application.

Capture sequence:
  1. Snapshot every clipboard format, so the user's clipboard can be restored.
  2. Wait until the Alt key of the hotkey is released. Otherwise the target
     application receives Ctrl+Alt+C, which is not the Copy command.
  3. Put a unique marker on the clipboard, send Ctrl+C, and poll until the
     clipboard no longer contains the marker.
  4. Restore the original clipboard and emit the result.

The service never reads clipboard history and never uses stale text.
"""

import logging

from PySide6.QtCore import QByteArray, QElapsedTimer, QMimeData, QObject, QTimer, Signal
from PySide6.QtWidgets import QApplication

from config.settings import CAPTURE
from services import capture_logic
from services import win32_api
from services.capture_logic import CaptureOutcome, CaptureResult, CaptureState

log = logging.getLogger(__name__)

Snapshot = dict[str, bytes]


def snapshot_clipboard(clipboard) -> Snapshot:
    """Copy every clipboard format into plain bytes.

    QMimeData returned by the clipboard is owned by the clipboard and can be
    replaced at any time, so the data must be copied out immediately.
    """
    mime = clipboard.mimeData()
    if mime is None:
        return {}
    return {fmt: bytes(mime.data(fmt)) for fmt in mime.formats()}


def restore_clipboard(clipboard, snapshot: Snapshot) -> None:
    """Put a snapshot back on the clipboard.

    Best effort: formats that cannot be expressed as bytes (for example some
    application-private handles) may not survive the round trip.
    """
    if not snapshot:
        clipboard.clear()
        return
    mime = QMimeData()
    for fmt, raw in snapshot.items():
        mime.setData(fmt, QByteArray(raw))
    clipboard.setMimeData(mime)


class ClipboardCaptureService(QObject):
    """Runs one capture at a time, driven by a QTimer (no blocking sleeps)."""

    capture_finished = Signal(object)  # emits CaptureResult

    def __init__(self, parent=None):
        super().__init__(parent)
        self._state = CaptureState.IDLE
        self._marker = ""
        self._snapshot: Snapshot | None = None
        self._clock = QElapsedTimer()
        self._timer = QTimer(self)
        self._timer.setInterval(CAPTURE.poll_interval_ms)
        self._timer.timeout.connect(self._on_tick)

    @property
    def is_busy(self) -> bool:
        return self._state is not CaptureState.IDLE

    def start(self) -> bool:
        """Begin a capture. Returns False if one is already running."""
        if self.is_busy:
            log.info("Capture ignored: another capture is still running")
            return False

        clipboard = QApplication.clipboard()
        try:
            self._snapshot = snapshot_clipboard(clipboard)
        except Exception:
            log.exception("Could not read the clipboard")
            self._finish(CaptureResult(CaptureOutcome.CLIPBOARD_ERROR))
            return True

        self._marker = capture_logic.create_marker()
        self._state = CaptureState.WAITING_FOR_ALT_RELEASE
        self._clock.start()
        self._timer.start()
        return True

    # ------------------------------------------------------------------
    # State machine
    # ------------------------------------------------------------------

    def _on_tick(self) -> None:
        try:
            if self._state is CaptureState.WAITING_FOR_ALT_RELEASE:
                self._tick_wait_for_alt()
            elif self._state is CaptureState.WAITING_FOR_COPY:
                self._tick_wait_for_copy()
        except Exception:
            # Never let an exception escape a Qt slot silently.
            log.exception("Unexpected error during text capture")
            self._finish(CaptureResult(CaptureOutcome.CLIPBOARD_ERROR))

    def _tick_wait_for_alt(self) -> None:
        if win32_api.is_key_down(win32_api.VK_MENU):
            if self._clock.elapsed() > CAPTURE.alt_release_timeout_ms:
                self._finish(CaptureResult(CaptureOutcome.ALT_STILL_HELD))
            return
        self._send_copy()

    def _send_copy(self) -> None:
        QApplication.clipboard().setText(self._marker)
        try:
            win32_api.send_ctrl_c()
        except win32_api.InputBlockedError:
            log.exception("Ctrl+C could not be delivered")
            self._finish(CaptureResult(CaptureOutcome.INPUT_BLOCKED))
            return
        self._state = CaptureState.WAITING_FOR_COPY
        self._clock.restart()

    def _tick_wait_for_copy(self) -> None:
        current = QApplication.clipboard().text()
        result = capture_logic.evaluate_copy(current, self._marker)
        if result is not None:
            self._finish(result)
            return
        if self._clock.elapsed() > CAPTURE.copy_timeout_ms:
            self._finish(CaptureResult(CaptureOutcome.NO_SELECTION))

    def _finish(self, result: CaptureResult) -> None:
        self._timer.stop()
        self._state = CaptureState.IDLE
        self._marker = ""

        if self._snapshot is not None:
            try:
                restore_clipboard(QApplication.clipboard(), self._snapshot)
            except Exception:
                log.exception("Could not restore the original clipboard")
            self._snapshot = None

        self.capture_finished.emit(result)
