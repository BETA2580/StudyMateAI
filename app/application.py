"""Application controller: connects the window, bubble, hotkey and capture service.

The controller is the only module that knows about all the others. Each UI
or service class stays independent and communicates through Qt signals.
"""

import logging

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from app.hotkey_manager import HotkeyManager, HotkeyRegistrationError
from config.settings import HOTKEY_ID, HOTKEY_MODIFIERS, HOTKEY_VIRTUAL_KEY
from services import win32_api
from services.capture_logic import CaptureOutcome, CaptureResult
from services.clipboard_service import ClipboardCaptureService
from ui.floating_bubble import FloatingBubble
from ui.main_window import MainWindow

log = logging.getLogger(__name__)

CAPTURE_MESSAGES = {
    CaptureOutcome.NO_SELECTION: (
        "No text was selected. Select a word or sentence in the PDF, then press Alt + Q."
    ),
    CaptureOutcome.ALT_STILL_HELD: "Alt is still held down. Release Alt and try again.",
    CaptureOutcome.CLIPBOARD_ERROR: (
        "The clipboard could not be accessed. Another program may be using it."
    ),
    CaptureOutcome.INPUT_BLOCKED: (
        "Ctrl+C could not be sent to the active window. The PDF reader may be running "
        "with higher privileges than StudyMate AI."
    ),
}


def hotkey_error_message(error: Exception) -> str:
    if isinstance(error, HotkeyRegistrationError):
        if error.error_code == win32_api.ERROR_HOTKEY_ALREADY_REGISTERED:
            return (
                "Alt + Q is already used by another program. Close that program, "
                "or change HOTKEY_VIRTUAL_KEY in config/settings.py."
            )
        return f"Could not register Alt + Q (Windows error {error.error_code})."
    return "Global shortcuts are supported only on Windows."


class StudyMateApplication(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.window = MainWindow()
        self.bubble = FloatingBubble()
        self.hotkey = HotkeyManager(HOTKEY_ID, HOTKEY_MODIFIERS, HOTKEY_VIRTUAL_KEY, self)
        self.capture = ClipboardCaptureService(self)
        self._connect_signals()

    def _connect_signals(self) -> None:
        self.window.minimize_requested.connect(self._minimize_to_bubble)
        self.window.close_requested.connect(QApplication.quit)
        self.bubble.restore_requested.connect(self._show_window)
        self.hotkey.activated.connect(self._on_hotkey)
        self.capture.capture_finished.connect(self._on_capture_finished)

    def start(self) -> None:
        self.window.show()
        try:
            self.hotkey.register()
        except (HotkeyRegistrationError, OSError) as error:
            log.error("Hotkey registration failed: %s", error)
            self.window.show_status(hotkey_error_message(error), is_error=True)

    def shutdown(self) -> None:
        self.hotkey.unregister()
        self.bubble.close()

    # ------------------------------------------------------------------
    # Handlers
    # ------------------------------------------------------------------

    def _on_hotkey(self) -> None:
        # The window stays hidden until the capture finishes, so focus remains
        # on the PDF reader while Ctrl+C is sent.
        self.capture.start()

    def _on_capture_finished(self, result: CaptureResult) -> None:
        if result.outcome is CaptureOutcome.SUCCESS:
            self.window.set_selected_text(result.text)
            self.window.set_explanation("")
            self.window.show_status(
                "Text captured. Translation will be connected in the next phase."
            )
        else:
            self.window.show_status(CAPTURE_MESSAGES[result.outcome], is_error=True)
        self._show_window()

    def _minimize_to_bubble(self) -> None:
        self.window.hide()
        self.bubble.place_in_corner(QApplication.primaryScreen().availableGeometry())
        self.bubble.show()

    def _show_window(self) -> None:
        self.bubble.hide()
        self.window.show_window()
