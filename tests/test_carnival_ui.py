import unittest
import tkinter as tk
from scripts.gui import Manager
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
        self.assertTrue(manager.chrome.active)
        self.assertTrue(root.overrideredirect())
        manager.chrome.toggle_native()
        self.assertFalse(root.overrideredirect())

    def test_preferred_size_shows_build_and_install(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f'No desktop display: {error}')
        self.addCleanup(root.destroy)
        manager = Manager(root)
        root.geometry('1200x900')
        root.deiconify()
        manager.tabs.select(manager.main_tab)
        root.update()
        button = manager.build_button
        canvas = manager.main_scroll.canvas
        self.assertTrue(button.winfo_ismapped())
        self.assertLessEqual(button.winfo_rooty()+button.winfo_height(),
                             canvas.winfo_rooty()+canvas.winfo_height(),
                             'Build action should fit without scrolling at the preferred size')
        self.assertTrue(manager.install_button.winfo_ismapped())
        self.assertEqual(manager._layout_mode, (False, False))
