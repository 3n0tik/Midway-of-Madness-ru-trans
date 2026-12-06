import unittest
from src.window_chrome import (chrome_styles, WS_CAPTION, WS_SYSMENU,
                               WS_MINIMIZEBOX, WS_MAXIMIZEBOX, WS_THICKFRAME,
                               WS_EX_APPWINDOW, WS_EX_TOOLWINDOW)

class ChromeStyleTests(unittest.TestCase):
    def test_caption_removed_without_disabling_native_window_management(self):
        visible = 0x10000000
        style, exstyle = chrome_styles(visible | WS_CAPTION, WS_EX_TOOLWINDOW | 8)
        self.assertEqual(style & WS_CAPTION, 0)
        self.assertTrue(style & visible)
        for flag in (WS_SYSMENU, WS_MINIMIZEBOX, WS_MAXIMIZEBOX, WS_THICKFRAME):
            self.assertTrue(style & flag)
        self.assertTrue(exstyle & WS_EX_APPWINDOW)
        self.assertFalse(exstyle & WS_EX_TOOLWINDOW)
        self.assertTrue(exstyle & 8)
        self.assertEqual(chrome_styles(style, exstyle), (style, exstyle))
