import unittest
import tkinter as tk
from scripts.gui import Manager
from src.window_layout import initial_geometry, layout_mode, work_area
from src.window_chrome import GWL_STYLE, GWL_EXSTYLE, WS_CAPTION, WS_EX_APPWINDOW, WS_EX_TOOLWINDOW, WS_SYSMENU
from unittest.mock import patch
import sys

class CarnivalUiTests(unittest.TestCase):
    def test_manager_layout_and_safe_defaults(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        root.withdraw()
        manager = Manager(root)
        root.update_idletasks()
        self.assertTrue(manager.dry_run.get())
        self.assertFalse(hasattr(manager, 'game_dry_run'))
        self.assertEqual(len(manager.metrics), 4)
        self.assertGreater(len(manager.controls), 10)
        manager.write('Проверка журнала')
        self.assertIn('Проверка журнала', manager.last_log.get())
        manager.clear_log()
        self.assertEqual(manager.log.get('1.0', 'end-1c'), '')

    def test_install_actions_are_outside_scroll_area(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root)
        root.geometry('1040x680')
        root.deiconify()
        manager.tabs.select(manager.main_tab)
        root.update()
        button = manager.install_button
        self.assertEqual(manager.tabs.select(), str(manager.main_tab))
        self.assertTrue(button.winfo_ismapped(),
                        f'root={root.winfo_geometry()}, panel={manager.game_panel.winfo_geometry()}, '
                        f'mapped={root.winfo_ismapped()}/{manager.game_panel.winfo_ismapped()}')
        self.assertGreater(button.winfo_height(), 1)
        self.assertLessEqual(button.winfo_rooty() + button.winfo_height(),
                             root.winfo_rooty() + root.winfo_height())
        self.assertNotIn(str(manager.main_scroll), str(button))
        self.assertFalse(hasattr(manager, 'game_dry_run'))

    def test_game_install_confirmation_and_preview(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        root.withdraw()
        manager = Manager(root)
        with patch('scripts.gui.messagebox.askyesno', return_value=False) as confirm, \
                patch('scripts.gui.threading.Thread') as thread:
            manager.start('game_install')
            confirm.assert_called_once()
            thread.assert_not_called()
        with patch('scripts.gui.messagebox.askyesno') as confirm, \
                patch('scripts.gui.threading.Thread') as thread:
            manager.start('game_install', dry_override=True)
            confirm.assert_not_called()
            self.assertTrue(thread.call_args.kwargs['args'][1]['dry_run'])
            self.assertFalse(thread.call_args.kwargs['args'][1]['confirmed'])

    @unittest.skipUnless(sys.platform == 'win32', 'Windows chrome')
    def test_custom_chrome_and_native_fallback(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root, custom_chrome=True)
        root.update()
        self.assertIsNotNone(manager.chrome)
        self.assertTrue(manager.chrome.active, manager.chrome.last_error)
        self.assertFalse(root.overrideredirect())
        chrome = manager.chrome
        api, hwnd = chrome.user32(), chrome.hwnd()
        style = api.GetWindowLongW(hwnd, GWL_STYLE)
        exstyle = api.GetWindowLongW(hwnd, GWL_EXSTYLE)
        self.assertEqual(style & WS_CAPTION, WS_CAPTION)
        self.assertIsNotNone(chrome._subclass)
        self.assertEqual(chrome._subclass_hwnd, hwnd)
        self.assertTrue(api.IsWindowVisible(hwnd))
        self.assertTrue(style & WS_SYSMENU)
        self.assertTrue(exstyle & WS_EX_APPWINDOW)
        self.assertFalse(exstyle & WS_EX_TOOLWINDOW)
        manager.chrome.toggle_native()
        self.assertFalse(root.overrideredirect())
        self.assertEqual(api.GetWindowLongW(hwnd, GWL_STYLE) & WS_CAPTION, WS_CAPTION)
        self.assertIsNone(chrome._subclass)
        self.assertFalse(chrome.active)

    def test_available_size_shows_build_and_install(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root)
        (width, height, x, y), _ = initial_geometry(work_area(root))
        root.geometry(f'{width}x{height}{x:+d}{y:+d}')
        root.deiconify()
        manager.tabs.select(manager.main_tab)
        root.update()
        manager.adapt_layout()
        root.update()
        actual_size = root.winfo_width(), root.winfo_height()
        expected_mode = layout_mode(*actual_size)
        self.assertEqual(manager._layout_mode, expected_mode,
                         f'requested={(width, height)}, actual={actual_size}')
        self.assertEqual(bool(manager.side.winfo_manager()), not expected_mode[0])
        self.assertEqual(bool(manager.quality_hint.winfo_manager()), not expected_mode[1])
        button = manager.build_button
        canvas = manager.main_scroll.viewport
        self.assertTrue(button.winfo_ismapped())
        if expected_mode == (False, False):
            self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),
                                 canvas.winfo_rooty()+canvas.winfo_height(),
                                 'Build action should fit without scrolling at the preferred size')
        else:
            # Compact desktops must allow reaching every action by scrolling.
            manager.main_scroll.scroll_to(1)
            root.update()
            self.assertGreaterEqual(button.winfo_rooty(), canvas.winfo_rooty())
            self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),
                                 canvas.winfo_rooty()+canvas.winfo_height())
        self.assertTrue(manager.install_button.winfo_ismapped())
        self.assertLessEqual(manager.install_button.winfo_rooty()+manager.install_button.winfo_height(),
                             root.winfo_rooty()+root.winfo_height())

    @unittest.skipUnless(sys.platform == 'win32', 'Windows chrome')
    def test_initial_page_is_mapped_without_tab_switch(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root, custom_chrome=True)
        settled = tk.BooleanVar(root, False)
        root.after(250, lambda: settled.set(True))
        root.wait_variable(settled)
        root.update_idletasks()
        self.assertEqual(manager.tabs.select(), str(manager.main_tab))
        pane = manager.main_scroll
        self.assertTrue(pane.viewport.winfo_ismapped())
        self.assertTrue(pane.content.winfo_ismapped())
        self.assertTrue(manager.build_button.winfo_ismapped())
        self.assertGreater(pane.content.winfo_width(), 1)
        self.assertGreater(pane.content.winfo_height(), 1)
        self.assertEqual(pane.content.winfo_manager(), 'place')
        self.assertIs(pane.content.master, pane.viewport)

    def test_tab_navigation_uses_real_frame_pages(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root)
        root.update()
        tabs = manager.tabs
        pages = list(tabs._buttons)
        self.assertEqual(tabs.select(), str(manager.main_tab))
        for page in (pages[1], pages[2], pages[0]):
            tabs.select(page)
            root.update()
            self.assertTrue(page.winfo_ismapped())
            self.assertEqual(tabs.select(), str(page))
            self.assertTrue(all(not other.winfo_ismapped() for other in pages if other is not page))
        self.assertTrue(manager.main_scroll.content.winfo_ismapped())
        self.assertTrue(manager.build_button.winfo_ismapped())
