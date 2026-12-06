import unittest
from src.window_chrome import (chrome_styles, WS_CAPTION, WS_SYSMENU,
                               WS_MINIMIZEBOX, WS_MAXIMIZEBOX, WS_THICKFRAME,
                               WS_EX_APPWINDOW, WS_EX_TOOLWINDOW)

class ChromeStyleTests(unittest.TestCase):
    def test_native_window_style_is_preserved_and_shell_flags_corrected(self):
        original = (0x10000000 | WS_CAPTION | WS_SYSMENU |
                    WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_THICKFRAME)
        style, exstyle = chrome_styles(original, WS_EX_TOOLWINDOW | 8)
        self.assertEqual(style, original)
        self.assertTrue(exstyle & WS_EX_APPWINDOW)
        self.assertFalse(exstyle & WS_EX_TOOLWINDOW)
        self.assertTrue(exstyle & 8)
        self.assertEqual(chrome_styles(style, exstyle), (style, exstyle))
