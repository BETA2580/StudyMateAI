"""Thin, typed wrapper around the Win32 calls used by StudyMate AI.

Every ctypes detail lives in this module so the rest of the code never
touches raw Windows structures.

On non-Windows systems the functions raise Win32Unavailable. This lets the
application fail with a clear message and lets the unit tests run anywhere.
"""

import ctypes
import sys
from ctypes import wintypes

# --- Constants (WinUser.h) --------------------------------------------------
WM_HOTKEY = 0x0312
ERROR_HOTKEY_ALREADY_REGISTERED = 1409

VK_MENU = 0x12      # Alt key
VK_CONTROL = 0x11
VK_C = 0x43

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
ASYNC_KEY_DOWN_MASK = 0x8000


class Win32Unavailable(OSError):
    """A Windows-only API was called on another operating system."""


class InputBlockedError(OSError):
    """SendInput did not deliver every event (for example due to UIPI)."""


# --- Structures for SendInput ------------------------------------------------
# Fixed-width ctypes types are used on purpose. wintypes.DWORD maps to c_ulong,
# which is 4 bytes on Windows but 8 bytes on Linux, so the layout would change
# between platforms. c_uint32 and friends are the same size everywhere.
# These mirror the C definitions exactly. The INPUT union must contain
# MOUSEINPUT, because it is the largest member and sets the struct size.

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_uint16),
        ("wScan", ctypes.c_uint16),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_size_t),  # ULONG_PTR
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_uint32),
        ("wParamL", ctypes.c_uint16),
        ("wParamH", ctypes.c_uint16),
    ]


class _InputUnion(ctypes.Union):
    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("u", _InputUnion),
    ]


# --- Lazy DLL loading --------------------------------------------------------
_user32 = None


def is_supported() -> bool:
    return sys.platform == "win32"


def _get_user32():
    """Load user32.dll once, with argument types declared explicitly."""
    global _user32
    if not is_supported():
        raise Win32Unavailable(f"Win32 API is not available on {sys.platform}")
    if _user32 is None:
        lib = ctypes.WinDLL("user32", use_last_error=True)

        lib.RegisterHotKey.argtypes = [
            wintypes.HWND, ctypes.c_int, ctypes.c_uint, ctypes.c_uint,
        ]
        lib.RegisterHotKey.restype = ctypes.c_int

        lib.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        lib.UnregisterHotKey.restype = ctypes.c_int

        lib.GetAsyncKeyState.argtypes = [ctypes.c_int]
        lib.GetAsyncKeyState.restype = ctypes.c_short

        lib.SendInput.argtypes = [
            ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int,
        ]
        lib.SendInput.restype = ctypes.c_uint

        _user32 = lib
    return _user32


# --- Public functions --------------------------------------------------------

def register_hotkey(hotkey_id: int, modifiers: int, virtual_key: int) -> bool:
    """Register a thread-level hotkey. Returns False on failure."""
    return bool(_get_user32().RegisterHotKey(None, hotkey_id, modifiers, virtual_key))


def unregister_hotkey(hotkey_id: int) -> None:
    _get_user32().UnregisterHotKey(None, hotkey_id)


def last_error() -> int:
    """Return the Win32 error code captured by the last failed call."""
    return ctypes.get_last_error()


def read_message(message_address: int) -> tuple[int, int]:
    """Read (message, wParam) from a native MSG pointer passed to an event filter."""
    _get_user32()  # Guarantees we are on Windows before touching the pointer.
    msg = wintypes.MSG.from_address(message_address)
    return msg.message, msg.wParam


def is_key_down(virtual_key: int) -> bool:
    """True while the physical key is held down right now."""
    state = _get_user32().GetAsyncKeyState(virtual_key)
    return bool(state & ASYNC_KEY_DOWN_MASK)


def send_ctrl_c() -> None:
    """Send a real Ctrl+C key sequence to the focused application."""
    _send_key_sequence([
        (VK_CONTROL, 0),
        (VK_C, 0),
        (VK_C, KEYEVENTF_KEYUP),
        (VK_CONTROL, KEYEVENTF_KEYUP),
    ])


def _send_key_sequence(events: list[tuple[int, int]]) -> None:
    count = len(events)
    inputs = (INPUT * count)()
    for index, (virtual_key, flags) in enumerate(events):
        item = inputs[index]
        item.type = INPUT_KEYBOARD
        item.ki.wVk = virtual_key
        item.ki.dwFlags = flags

    sent = _get_user32().SendInput(count, inputs, ctypes.sizeof(INPUT))
    if sent != count:
        raise InputBlockedError(
            f"SendInput delivered {sent} of {count} events "
            f"(Win32 error {last_error()})"
        )
