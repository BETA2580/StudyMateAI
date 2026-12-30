import ctypes
import sys
import unittest

from services import win32_api


class StructLayoutTests(unittest.TestCase):
    """The SendInput structs must match the C layout exactly, or SendInput
    will reject or misread every event. These sizes are the documented ones."""

    def test_input_size_matches_windows_abi(self):
        expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
        self.assertEqual(ctypes.sizeof(win32_api.INPUT), expected)

    def test_keybdinput_size_matches_windows_abi(self):
        expected = 24 if ctypes.sizeof(ctypes.c_void_p) == 8 else 16
        self.assertEqual(ctypes.sizeof(win32_api.KEYBDINPUT), expected)


@unittest.skipIf(sys.platform == "win32", "Only meaningful on non-Windows systems")
class NonWindowsTests(unittest.TestCase):
    def test_win32_calls_raise_clear_error(self):
        with self.assertRaises(win32_api.Win32Unavailable):
            win32_api.send_ctrl_c()
        with self.assertRaises(win32_api.Win32Unavailable):
            win32_api.is_key_down(win32_api.VK_MENU)


if __name__ == "__main__":
    unittest.main()
