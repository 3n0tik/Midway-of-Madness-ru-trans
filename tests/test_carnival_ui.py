import unittest
import tkinter as tk
from scripts.gui import Manager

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
        self.assertTrue(manager.game_dry_run.get())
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
        root.update_idletasks()
        button = manager.install_button
        self.assertTrue(button.winfo_ismapped())
        self.assertLessEqual(button.winfo_rooty() + button.winfo_height(),
                             root.winfo_rooty() + root.winfo_height())
        self.assertNotIn(str(manager.main_scroll), str(button))
        self.assertTrue(manager.game_dry_run.get())
