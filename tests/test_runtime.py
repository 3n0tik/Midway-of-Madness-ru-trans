import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import sys

from src.runtime import resource_root
from src.selftest import check

class RuntimeTests(TestCase):
    def test_source_resource_root(self):
        self.assertTrue((resource_root()/'localization/english.json').is_file())

    def test_frozen_resource_root(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(sys, 'frozen', True, create=True), patch.object(sys, '_MEIPASS', temp, create=True):
                self.assertEqual(resource_root(), Path(temp).resolve())

    def test_selftest(self):
        self.assertTrue(check()['passed'])
