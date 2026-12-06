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
