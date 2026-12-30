import unittest

from services.capture_logic import (
    CaptureOutcome,
    create_marker,
    evaluate_copy,
    normalize_selection,
)


class CaptureLogicTests(unittest.TestCase):
    def test_markers_are_unique(self):
        self.assertNotEqual(create_marker(), create_marker())

    def test_copy_not_done_yet_returns_none(self):
        marker = create_marker()
        self.assertIsNone(evaluate_copy(marker, marker))

    def test_empty_clipboard_after_copy_is_no_selection(self):
        # An image or file copied instead of text appears as an empty string.
        result = evaluate_copy("", create_marker())
        self.assertEqual(result.outcome, CaptureOutcome.NO_SELECTION)

    def test_whitespace_only_is_no_selection(self):
        result = evaluate_copy("  \r\n\t ", create_marker())
        self.assertEqual(result.outcome, CaptureOutcome.NO_SELECTION)

    def test_text_is_normalized(self):
        result = evaluate_copy("  hello\r\nworld  ", create_marker())
        self.assertEqual(result.outcome, CaptureOutcome.SUCCESS)
        self.assertEqual(result.text, "hello\nworld")

    def test_normalize_handles_bare_cr(self):
        self.assertEqual(normalize_selection("a\rb"), "a\nb")


if __name__ == "__main__":
    unittest.main()
