"""System-wide hotkey registration for Windows.

Design: RegisterHotKey is called with hwnd=NULL, so WM_HOTKEY is posted to
this thread's message queue. The Qt event loop runs on this same thread, so a
QAbstractNativeEventFilter receives the message and turns it into a Qt signal.
This works while other applications (for example a PDF reader) have focus,
because the hotkey is handled by the operating system before any window sees it.
"""

import logging

from PySide6.QtCore import QAbstractNativeEventFilter, QObject, Signal
from PySide6.QtWidgets import QApplication

from services import win32_api

log = logging.getLogger(__name__)


class HotkeyRegistrationError(RuntimeError):
    """RegisterHotKey returned failure. error_code is the Win32 error."""

    def __init__(self, error_code: int):
        super().__init__(f"RegisterHotKey failed (Win32 error {error_code})")
        self.error_code = error_code


class _NativeHotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, hotkey_id: int, on_hotkey):
        super().__init__()
        self._hotkey_id = hotkey_id
        self._on_hotkey = on_hotkey

    def nativeEventFilter(self, event_type, message):
        message_id, wparam = win32_api.read_message(int(message))
        if message_id == win32_api.WM_HOTKEY and wparam == self._hotkey_id:
            self._on_hotkey()
            return True, 0
        return False, 0


class HotkeyManager(QObject):
    activated = Signal()

    def __init__(self, hotkey_id: int, modifiers: int, virtual_key: int, parent=None):
        super().__init__(parent)
        self._id = hotkey_id
        self._modifiers = modifiers
        self._virtual_key = virtual_key
        # Qt does not own this filter, so we must keep a reference to it.
        self._native_filter: _NativeHotkeyFilter | None = None
        self.is_registered = False

    def register(self) -> None:
        """Register the hotkey. Raises HotkeyRegistrationError or Win32Unavailable."""
        if self.is_registered:
            return
        if not win32_api.register_hotkey(self._id, self._modifiers, self._virtual_key):
            raise HotkeyRegistrationError(win32_api.last_error())

        self._native_filter = _NativeHotkeyFilter(self._id, self._emit_activated)
        QApplication.instance().installNativeEventFilter(self._native_filter)
        self.is_registered = True
        log.info("Global hotkey registered (id=%s)", self._id)

    def unregister(self) -> None:
        if not self.is_registered:
            return
        try:
            win32_api.unregister_hotkey(self._id)
        except OSError:
            log.exception("UnregisterHotKey failed")
        app = QApplication.instance()
        if app is not None and self._native_filter is not None:
            app.removeNativeEventFilter(self._native_filter)
        self._native_filter = None
        self.is_registered = False

    def _emit_activated(self) -> None:
        self.activated.emit()
