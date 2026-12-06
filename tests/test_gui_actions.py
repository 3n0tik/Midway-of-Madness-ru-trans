import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.build import SECTION, NAMES
from scripts.package import package
from src.keyvalues import render
from src.gui_actions import run_action, selected_package, selected_archive

class GuiActionsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        source = self.home/'source'
        source.mkdir()
        (source/NAMES[0]).write_bytes(render({'x':'Hello'}, 'english'))
        (source/NAMES[1]).write_bytes(render({}))
        en, ru = self.home/'en.json', self.home/'ru.json'
        en.write_text(json.dumps({SECTION:{'x':'Hello'}}), encoding='utf-8')
        ru.write_text(json.dumps({SECTION:{'x':'Привет'}}), encoding='utf-8')
        self.pkg = self.home/'pkg'
        package(source, self.pkg, english=en, russian=ru)

    def act(self, action, **kwargs):
        return run_action(action, folder=str(self.pkg), home=self.home, **kwargs)

    def test_verify_summary(self):
        result = self.act('verify')
        self.assertTrue(result['verified'])
        self.assertEqual(result['event']['translated'], 1)
        self.assertEqual(result['subtitles'], {})

    def test_lifecycle_and_dry_run(self):
        self.assertEqual(self.act('status')['state'], 'not_installed')
        self.assertEqual(self.act('install', dry_run=True)['state'], 'planned')
        self.assertFalse((self.home/'MidwayInstallTest').exists())
        self.assertEqual(self.act('install')['state'], 'installed')
        self.assertTrue(self.act('status')['package_matches'])
        self.assertEqual(self.act('update')['state'], 'unchanged')
        self.assertEqual(self.act('remove')['state'], 'removed')
        self.assertEqual(self.act('status')['state'], 'not_installed')
        self.assertTrue(self.pkg.exists())

    def test_build_external_unique_paths_and_options(self):
        archive = self.home/'pak01_dir.vpk'
        archive.write_bytes(b'fake')
        with patch('src.gui_actions.package') as build, patch('src.gui_actions.summarize') as summary:
            summary.side_effect = lambda path: {'package': str(path)}
            first = run_action('build', archive=str(archive), home=self.home, subtitles=False, dota_keys=True)
            second = run_action('build', archive=str(archive), home=self.home)
        self.assertNotEqual(first['package'], second['package'])
        self.assertEqual(Path(first['package']).parent, self.home/'MidwayBuilds')
        self.assertEqual(build.call_args_list[0].kwargs, {'vpk':True,'subtitles':False,'dota_keys':True})
        self.assertEqual(archive.read_bytes(), b'fake')

    def test_auto_location(self):
        with patch('src.gui_actions.locate_archive', return_value=self.home/'pak01_dir.vpk'):
            self.assertEqual(self.act('locate')['archive'], str(self.home/'pak01_dir.vpk'))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            selected_package(' ')
        with self.assertRaises(ValueError):
            selected_archive(str(self.home/'not-a-game'))
        with self.assertRaises(ValueError):
            self.act('arbitrary')
