"""Application-wide configuration constants.

Only non-secret, tunable values live here. The Gemini API key will be read
from a .env file in Phase 3 and must never be hard-coded in this module.
"""

from dataclasses import dataclass

APP_NAME = "StudyMate AI"

# ---------------------------------------------------------------------------
# Global hotkey (Windows RegisterHotKey)
# ---------------------------------------------------------------------------
# Any number that is unique inside this process.
HOTKEY_ID = 0x5301
# MOD_ALT (0x0001) | MOD_NOREPEAT (0x4000): do not fire repeatedly while held.
HOTKEY_MODIFIERS = 0x0001 | 0x4000
# Virtual-key code of the Q key.
HOTKEY_VIRTUAL_KEY = 0x51


@dataclass(frozen=True)
class WindowSettings:
    default_width: int = 430
    default_height: int = 400
    min_width: int = 360
    min_height: int = 300
    # Distance in pixels from the window border where resizing starts.
    resize_margin: int = 6
    title_bar_height: int = 42
    # Movement in pixels before a press becomes a drag (protects clicks).
    drag_threshold: int = 5
    bubble_size: int = 60
    # Distance of the floating bubble from the screen corner.
    bubble_edge_margin: int = 24


@dataclass(frozen=True)
class CaptureSettings:
    # How long to wait for the user to release Alt before giving up.
    alt_release_timeout_ms: int = 800
    # How long to wait for the source app to update the clipboard after Ctrl+C.
    copy_timeout_ms: int = 1000
    # Polling interval shared by both waits.
    poll_interval_ms: int = 15


WINDOW = WindowSettings()
CAPTURE = CaptureSettings()
