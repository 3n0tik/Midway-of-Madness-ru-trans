import tempfile
import struct
import zlib
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.build import SECTION, NAMES
from scripts.package import package, INDEX, CHUNK
from src.keyvalues import render
from src.game_install import deploy_game, game_status, MARKER
from src.install_audit import audit_install, compare_entries
import json

class GameInstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        source = root/'source'
        source.mkdir()
        (source/NAMES[0]).write_bytes(render({'x':'Hello'}, 'english'))
        (source/NAMES[1]).write_bytes(render({}))
        en, ru = root/'en.json', root/'ru.json'
        en.write_text('{"dark_carnival_game_mode":{"x":"Hello"}}', encoding='utf-8')
        ru.write_text('{"dark_carnival_game_mode":{"x":"Привет"}}', encoding='utf-8')
        self.pkg = root/'package'
        package(source, self.pkg, english=en, russian=ru)
        self.archive = root/'game/dota/pak01_dir.vpk'
        self.archive.parent.mkdir(parents=True)
        self.archive.write_bytes(b'original')
        self.target = root/'game/dota_russian'
        self.target.mkdir()
        (self.target/'pak01_dir.vpk').write_bytes(b'foreign original')
        mock = patch('src.game_install.source_status', return_value={'state':'fresh'})
        self.freshness = mock.start()
        self.addCleanup(mock.stop)

    def act(self, action, **kwargs):
        return deploy_game(action, self.archive, self.pkg if action=='install' else None, **kwargs)

    def test_lifecycle_and_dry_run(self):
        self.assertEqual(self.act('install')['state'], 'planned')
        self.assertFalse((self.target/MARKER).exists())
        self.assertEqual(self.act('install', dry_run=False, confirmed=True)['state'], 'installed')
        self.assertEqual(game_status(self.archive)['state'], 'installed')
        self.assertEqual(self.act('remove', dry_run=False, confirmed=True)['state'], 'removed')
        self.assertEqual((self.target/'pak01_dir.vpk').read_bytes(), b'foreign original')
        self.assertEqual(self.archive.read_bytes(), b'original')

    def test_deep_audit(self):
        self.act('install', dry_run=False, confirmed=True)
        home = self.pkg.parent
        report = audit_install(self.archive, self.pkg, home)
        self.assertTrue(report['disk_verified'])
        self.assertEqual(report['matching_keys'], 1)
        self.assertEqual(report['expected_keys'], 1)
        self.assertEqual(report['runtime_loading'], 'not_verified')
        self.assertTrue(Path(report['report']).is_file())
        (self.target/CHUNK).write_bytes(b'changed')
        report = audit_install(self.archive, self.pkg, home)
        self.assertFalse(report['disk_verified'])
        self.assertEqual(report['ownership_state'], 'modified')
        self.assertEqual((self.target/CHUNK).read_bytes(), b'changed')

    def test_compare_keys(self):
        result = compare_entries({'a':'Привет', 'b':'Мир'}, {'a':'Hello', 'c':'Extra'}, {'a':'Hello'}, {})
        self.assertEqual(result['missing_keys'], ['b'])
        self.assertEqual(result['unexpected_keys'], ['c'])
        self.assertEqual(result['matching_keys'], 0)
        self.assertEqual(result['same_as_current_english'], ['a'])
        self.assertEqual(len(result['latin_only']), 2)

    def test_refuse_foreign_files(self):
        (self.target/INDEX).write_bytes(b'foreign')
        with self.assertRaises(ValueError):
            self.act('install')
        with self.assertRaises(ValueError):
            self.act('remove', dry_run=False, confirmed=True)
        self.assertEqual((self.target/INDEX).read_bytes(), b'foreign')

    def test_refuse_modified_file(self):
        self.act('install', dry_run=False, confirmed=True)
        (self.target/CHUNK).write_bytes(b'modified')
        with self.assertRaises(ValueError):
            self.act('remove', dry_run=False, confirmed=True)
        self.assertEqual((self.target/CHUNK).read_bytes(), b'modified')

    def test_requires_confirmation_and_freshness(self):
        with self.assertRaises(ValueError):
            self.act('install', dry_run=False)
        self.freshness.return_value = {'state':'stale'}
        with self.assertRaises(ValueError):
            self.act('install')
        self.assertFalse((self.target/MARKER).exists())

    def test_partial_removal(self):
        self.act('install', dry_run=False, confirmed=True)
        (self.target/INDEX).unlink()
        self.assertEqual(game_status(self.archive)['state'], 'partial')
        self.act('remove', dry_run=False, confirmed=True)
        self.assertEqual(game_status(self.archive)['state'], 'not_installed')

    def test_real_vpk_freshness_and_originals_unchanged(self):
        # Use a synthetic original VPK, without mocking freshness verification.
        raw = [render({'x':'Hello'}, 'english'), render({})]
        def write_source(texts):
            tree = b'txt\0resource/localization\0'
            chunk = b''
            for name, data in zip(NAMES, texts):
                tree += name[:-4].encode() + b'\0' + struct.pack(
                    '<IHHIIH', zlib.crc32(data), 0, 0, len(chunk), len(data), 0xffff)
                chunk += data
            tree += b'\0\0\0'
            self.archive.write_bytes(struct.pack('<III', 0x55aa1234, 1, len(tree))+tree)
            self.archive.with_name('pak01_000.vpk').write_bytes(chunk)
        write_source(raw)
        before = self.archive.read_bytes()
        chunk_before = self.archive.with_name('pak01_000.vpk').read_bytes()
        from scripts.package import status
        with patch('src.game_install.source_status', wraps=status):
            self.assertEqual(self.act('install', dry_run=False, confirmed=True)['state'], 'installed')
            self.act('remove', dry_run=False, confirmed=True)
            self.assertEqual(self.archive.read_bytes(), before)
            self.assertEqual(self.archive.with_name('pak01_000.vpk').read_bytes(), chunk_before)
            write_source([render({'x':'Changed'}, 'english'), raw[1]])
            with self.assertRaisesRegex(ValueError, 'resources changed'):
                self.act('install')
