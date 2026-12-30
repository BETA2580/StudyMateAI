"""Pure decision logic for selected-text capture.

This module has no Qt and no Win32 imports, so every rule here can be
unit-tested on any machine.

Known limitation: when no text is selected, some applications (for example
code editors) copy the whole current line on Ctrl+C. That copied line looks
exactly like a real selection, and nothing in the clipboard tells the two
cases apart. The captured text is therefore shown in an editable box so the
user can see and correct it.
"""

import uuid
from dataclasses import dataclass
from enum import Enum


class CaptureOutcome(Enum):
    SUCCESS = "success"
    NO_SELECTION = "no_selection"
    ALT_STILL_HELD = "alt_still_held"
    CLIPBOARD_ERROR = "clipboard_error"
    INPUT_BLOCKED = "input_blocked"


class CaptureState(Enum):
    IDLE = "idle"
    WAITING_FOR_ALT_RELEASE = "waiting_for_alt_release"
    WAITING_FOR_COPY = "waiting_for_copy"


@dataclass(frozen=True)
class CaptureResult:
    outcome: CaptureOutcome
    text: str = ""


def create_marker() -> str:
    """A unique sentinel placed on the clipboard before Ctrl+C.

    A fresh UUID per capture means a stale value from an earlier capture can
    never be mistaken for a new copy.
    """
    return f"__STUDYMATE_MARKER_{uuid.uuid4().hex}__"


def normalize_selection(raw: str) -> str:
    """Normalize Windows line endings and trim surrounding whitespace."""
    return raw.replace("\r\n", "\n").replace("\r", "\n").strip()


def evaluate_copy(current_text: str, marker: str) -> CaptureResult | None:
    """Decide whether the clipboard change caused by Ctrl+C is final.

    Returns None while the copy has not happened yet (the marker is still
    on the clipboard). Returns a result once the clipboard has changed.
    An image or file copied instead of text arrives as "" and is treated as
    no text selection.
    """
    if current_text == marker:
        return None
    text = normalize_selection(current_text)
    if not text:
        return CaptureResult(CaptureOutcome.NO_SELECTION)
    return CaptureResult(CaptureOutcome.SUCCESS, text)
