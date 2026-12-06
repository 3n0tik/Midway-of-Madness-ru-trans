import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts.build import NAMES, SECTION
from scripts.package import package, INDEX, CHUNK
from src.keyvalues import render
from src.sandbox_install import deploy, status, MARKER

class SandboxInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.target = self.root/'MidwayInstallTest'
        self.source = self.root/'source'
        self.source.mkdir()
        (self.source/NAMES[0]).write_bytes(render({'x':'Hello'}, 'english'))
        (self.source/NAMES[1]).write_bytes(render({}))
        self.en = self.root/'en.json'
        self.ru = self.root/'ru.json'
        self.en.write_text(json.dumps({SECTION:{'x':'Hello'}}), encoding='utf-8')
        self.p1 = self.build('package1', 'Привет')
        self.p2 = self.build('package2', 'Здравствуй')

    def build(self, name, translation):
        self.ru.write_text(json.dumps({SECTION:{'x':translation}}), encoding='utf-8')
        out = self.root/name
        package(self.source, out, english=self.en, russian=self.ru)
        return out

    def test_full_lifecycle(self):
        self.assertEqual(status(self.target)['state'], 'not_installed')
        self.assertEqual(deploy('install', self.target, self.p1)['state'], 'installed')
        self.assertTrue(status(self.target, self.p1)['package_matches'])
        self.assertEqual(status(self.target, self.p2)['state'], 'update_available')
        self.assertEqual(deploy('update', self.target, self.p2)['state'], 'installed')
        self.assertEqual((self.target/CHUNK).read_bytes(), (self.p2/CHUNK).read_bytes())
        self.assertEqual(deploy('update', self.target, self.p2)['state'], 'unchanged')
        self.assertEqual(deploy('remove', self.target)['state'], 'removed')
        self.assertFalse(self.target.exists())
        self.assertEqual(deploy('remove', self.target)['state'], 'not_installed')
        self.assertTrue(self.p1.exists() and self.p2.exists())

    def test_dry_run_no_writes(self):
        before = set(self.root.iterdir())
        self.assertEqual(deploy('install', self.target, self.p1, dry_run=True)['state'], 'planned')
        self.assertEqual(set(self.root.iterdir()), before)
        deploy('install', self.target, self.p1)
        original = (self.target/CHUNK).read_bytes()
        deploy('update', self.target, self.p2, dry_run=True)
        deploy('remove', self.target, dry_run=True)
        self.assertEqual((self.target/CHUNK).read_bytes(), original)

    def test_unmanaged_and_foreign_files(self):
        self.target.mkdir()
        foreign = self.target/INDEX
        foreign.write_bytes(b'foreign')
        for action in ('install', 'update', 'remove'):
            with self.assertRaises(ValueError):
                deploy(action, self.target, self.p1 if action != 'remove' else None)
        self.assertEqual(foreign.read_bytes(), b'foreign')
        foreign.unlink()
        self.target.rmdir()
        deploy('install', self.target, self.p1)
        extra = self.target/'other.txt'
        extra.write_text('keep')
        with self.assertRaises(ValueError):
            deploy('remove', self.target)
        self.assertEqual(extra.read_text(), 'keep')

    def test_corrupt_package_or_owned_file_refused(self):
        (self.p2/CHUNK).write_bytes(b'bad')
        deploy('install', self.target, self.p1)
        with self.assertRaises(ValueError):
            deploy('update', self.target, self.p2)
        self.assertTrue(status(self.target, self.p1)['package_matches'])
        (self.target/CHUNK).write_bytes(b'changed')
        with self.assertRaises(ValueError):
            deploy('remove', self.target)
        self.assertEqual((self.target/CHUNK).read_bytes(), b'changed')

    def test_game_paths_refused(self):
        for name in ('steamapps', 'dota_russian', 'game', 'dota 2 beta'):
            parent = self.root/name
            parent.mkdir()
            with self.assertRaises(ValueError):
                deploy('install', parent/'MidwayInstallTest', self.p1)
        custom = self.root/'custom'
        custom.mkdir()
        (custom/'gameinfo.gi').write_text('game')
        with self.assertRaises(ValueError):
            deploy('install', custom/'MidwayInstallTest', self.p1)

    def test_rollback_on_rename_failure(self):
        deploy('install', self.target, self.p1)
        rename = Path.rename
        def fail_incoming(path, dest):
            if path.name == 'incoming':
                raise OSError('simulated publish failure')
            return rename(path, dest)
        with patch.object(Path, 'rename', fail_incoming):
            with self.assertRaises(ValueError):
                deploy('update', self.target, self.p2)
        self.assertTrue(status(self.target, self.p1)['package_matches'])

    def test_existing_lock(self):
        lock = self.root/'.MidwayInstallTest.midway.lock'
        lock.write_text('busy')
        with self.assertRaises(FileExistsError):
            deploy('install', self.target, self.p1)
        self.assertEqual(lock.read_text(), 'busy')
        self.assertFalse(self.target.exists())

    def test_marker_tampering(self):
        deploy('install', self.target, self.p1)
        (self.target/MARKER).write_text('{}')
        with self.assertRaises(ValueError):
            deploy('remove', self.target)
        self.assertTrue((self.target/INDEX).exists())
