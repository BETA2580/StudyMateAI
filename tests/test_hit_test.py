import unittest

from ui.hit_test import ResizeEdge, cursor_for_edges, resize_edges

W, H, M = 430, 400, 6


class ResizeEdgeTests(unittest.TestCase):
    def test_center_has_no_edge(self):
        self.assertEqual(resize_edges(200, 200, W, H, M), ResizeEdge.NONE)
        self.assertIsNone(cursor_for_edges(resize_edges(200, 200, W, H, M)))

    def test_single_edges(self):
        self.assertEqual(resize_edges(0, 200, W, H, M), ResizeEdge.LEFT)
        self.assertEqual(resize_edges(W - 1, 200, W, H, M), ResizeEdge.RIGHT)
        self.assertEqual(resize_edges(200, 0, W, H, M), ResizeEdge.TOP)
        self.assertEqual(resize_edges(200, H - 1, W, H, M), ResizeEdge.BOTTOM)

    def test_corners(self):
        self.assertEqual(resize_edges(0, 0, W, H, M), ResizeEdge.LEFT | ResizeEdge.TOP)
        self.assertEqual(resize_edges(W - 1, 0, W, H, M), ResizeEdge.RIGHT | ResizeEdge.TOP)
        self.assertEqual(resize_edges(0, H - 1, W, H, M), ResizeEdge.LEFT | ResizeEdge.BOTTOM)
        self.assertEqual(resize_edges(W - 1, H - 1, W, H, M), ResizeEdge.RIGHT | ResizeEdge.BOTTOM)

    def test_boundaries_are_exact(self):
        self.assertEqual(resize_edges(M - 1, 200, W, H, M), ResizeEdge.LEFT)
        self.assertEqual(resize_edges(M, 200, W, H, M), ResizeEdge.NONE)
        self.assertEqual(resize_edges(W - M, 200, W, H, M), ResizeEdge.RIGHT)
        self.assertEqual(resize_edges(W - M - 1, 200, W, H, M), ResizeEdge.NONE)

    def test_cursor_keys(self):
        self.assertEqual(cursor_for_edges(ResizeEdge.LEFT), "horizontal")
        self.assertEqual(cursor_for_edges(ResizeEdge.TOP), "vertical")
        self.assertEqual(cursor_for_edges(ResizeEdge.LEFT | ResizeEdge.TOP), "diag_nwse")
        self.assertEqual(cursor_for_edges(ResizeEdge.RIGHT | ResizeEdge.BOTTOM), "diag_nwse")
        self.assertEqual(cursor_for_edges(ResizeEdge.RIGHT | ResizeEdge.TOP), "diag_nesw")
        self.assertEqual(cursor_for_edges(ResizeEdge.LEFT | ResizeEdge.BOTTOM), "diag_nesw")


if __name__ == "__main__":
    unittest.main()
