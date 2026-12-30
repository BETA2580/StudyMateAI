"""Pure geometry helpers for resizing a frameless window.

No Qt imports on purpose: this module can be unit-tested on any machine.
"""

from enum import Flag, auto


class ResizeEdge(Flag):
    NONE = 0
    LEFT = auto()
    RIGHT = auto()
    TOP = auto()
    BOTTOM = auto()


def resize_edges(x: int, y: int, width: int, height: int, margin: int) -> ResizeEdge:
    """Return which border(s) the point (x, y) is close to.

    Coordinates are relative to the window's top-left corner.
    """
    edges = ResizeEdge.NONE
    if x < margin:
        edges |= ResizeEdge.LEFT
    elif x >= width - margin:
        edges |= ResizeEdge.RIGHT

    if y < margin:
        edges |= ResizeEdge.TOP
    elif y >= height - margin:
        edges |= ResizeEdge.BOTTOM
    return edges


def cursor_for_edges(edges: ResizeEdge) -> str | None:
    """Map resize edges to a cursor key, or None when no resize applies.

    Keys: "horizontal", "vertical", "diag_nwse" (\\) and "diag_nesw" (/).
    """
    horizontal = bool(edges & (ResizeEdge.LEFT | ResizeEdge.RIGHT))
    vertical = bool(edges & (ResizeEdge.TOP | ResizeEdge.BOTTOM))

    if horizontal and vertical:
        is_nwse = edges in (
            ResizeEdge.TOP | ResizeEdge.LEFT,
            ResizeEdge.BOTTOM | ResizeEdge.RIGHT,
        )
        return "diag_nwse" if is_nwse else "diag_nesw"
    if horizontal:
        return "horizontal"
    if vertical:
        return "vertical"
    return None
