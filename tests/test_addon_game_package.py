"""Exercise the base VPK and migrated addon TXT together in a synthetic game.

Freshness checks use real synthetic VPK bytes. No installed Dota files, Steam
session, or network access are needed. Only the interrupted-publication test
injects a failure, at the boundary between the two installed VPK files.
"""
import json
from pathlib import Path
import os
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from scripts.build import NAMES, SECTION
from scripts.package import (
    package, status as package_status, verify, INDEX, CHUNK, REPORT,
)
from src import addon_install
from src.addon_localization import (
    ADDON_SECTION, DIRECTORY, EN as ADDON_EN, RU as ADDON_RU,
    EN_NAME as ADDON_EN_NAME, RU_NAME as ADDON_TXT,
)
from src.game_install import deploy_game, game_status, MARKER
from src.install_audit import audit_install
from src.keyvalues import parse, render
from src.vpk_reader import read_files
from src.vpk_writer import EVENT


class AddonGamePackageTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.game = self.root / 'installation' / 'game'
        self.archive = self.game / 'dota' / 'pak01_dir.vpk'
        self.archive.parent.mkdir(parents=True)
        self.target = self.game / 'dota_russian'
        self.target.mkdir()
        self.addon = self.game / DIRECTORY
        self.addon.mkdir(parents=True)
        self.addon_ru = self.addon / ADDON_TXT
        self.addon_en = self.addon / ADDON_EN_NAME
        self.core_english = {'hud': 'Event', 'base_official': 'Level', 'shared': 'Spell Shard'}
        self.core_russian = {'base_official': 'Уровень'}
        self._write_original_vpk()
        self.original_index = self.archive.read_bytes()
        self.original_chunk = self.archive.with_name('pak01_000.vpk').read_bytes()
        self.foreign_language_archive = self.target / 'pak01_dir.vpk'
        self.foreign_language_archive.write_bytes(b'original language archive: do not touch')
        self.addon_english = {
            'shared': 'Crystal',
            'new_ability': 'Damage %damage%',
            'official': 'Potion',
            'unreviewed': 'Brand new power',
        }
        self.addon_en.write_bytes(render(self.addon_english, 'english'))
        # Original RU deliberately lacks new_ability. A rebuild must not mistake
        # our installed translation of that key for Valve's official Russian.
        self.original_russian = render({
            'official': 'Зелье',
            'ru_only': 'Официальная строка',
        })
        self.addon_ru.write_bytes(self.original_russian)
        self.english = self.root / 'english.json'
        self.russian = self.root / 'russian.json'
        self.reference = {
            SECTION: {'hud': 'Event', 'shared': 'Spell Shard',
                      'new_ability': self.addon_english['new_ability'], 'official': 'Potion'},
            ADDON_SECTION: {'shared': 'Crystal'},
        }
        self.translations = {
            SECTION: {'hud': 'Балаган', 'shared': 'Осколок заклинания',
                      'new_ability': 'Урон %damage%', 'official': 'Не заменять официальный перевод'},
            ADDON_SECTION: {'shared': 'Кристалл'},
        }
        self._write_dictionaries()

    def _write_original_vpk(self):
        texts = (render(self.core_english, 'english'), render(self.core_russian))
        tree = b'txt\0resource/localization\0'
        chunk = b''
        for name, data in zip(NAMES, texts):
            tree += name[:-4].encode('ascii') + b'\0' + struct.pack(
                '<IHHIIH', zlib.crc32(data), 0, 0, len(chunk), len(data), 0xffff)
            chunk += data
        tree += b'\0\0\0'
        self.archive.write_bytes(struct.pack('<III', 0x55AA1234, 1, len(tree)) + tree)
        self.archive.with_name('pak01_000.vpk').write_bytes(chunk)

    def _write_dictionaries(self):
        for path, data in ((self.english, self.reference), (self.russian, self.translations)):
            path.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')

    def _build(self, name='package'):
        folder = self.root / name
        package(self.archive, folder, vpk=True, english=self.english, russian=self.russian)
        return folder

    def _install(self, folder):
        return deploy_game('install', self.archive, folder, dry_run=False, confirmed=True)

    def _remove(self):
        return deploy_game('remove', self.archive, dry_run=False, confirmed=True)

    def _audit(self, folder):
        summary = audit_install(self.archive, folder, self.root)
        detail = json.loads(Path(summary['report']).read_text(encoding='utf-8'))
        return summary, detail

    def _assert_original_core(self):
        self.assertEqual(self.archive.read_bytes(), self.original_index)
        self.assertEqual(self.archive.with_name('pak01_000.vpk').read_bytes(), self.original_chunk)
        self.assertEqual(self.foreign_language_archive.read_bytes(),
                         b'original language archive: do not touch')

    def _assert_removed(self, expected_russian):
        self.assertEqual(game_status(self.archive)['state'], 'not_installed')
        self.assertEqual(self.addon_ru.read_bytes(), expected_russian)
        for name in (INDEX, CHUNK, MARKER):
            self.assertFalse((self.target / name).exists())
        for name in (addon_install.MARKER, addon_install.BACKUP, addon_install.LOCK):
            self.assertFalse((self.addon / name).exists())
        self._assert_original_core()

    def test_build_install_audit_and_rebuild_use_original_russian(self):
        first = self._build()
        manifest = verify(first)
        self.assertEqual(manifest['schema'], 2)
        self.assertEqual(manifest['resources'], [EVENT])
        core = parse(read_files(first / INDEX, [EVENT])[EVENT])[1]
        addon = parse((first / ADDON_TXT).read_bytes())[1]
        self.assertEqual(core['shared'], 'Осколок заклинания')
        self.assertEqual(core['base_official'], 'Уровень')
        self.assertEqual(addon['shared'], 'Кристалл')
        self.assertEqual(addon['official'], 'Зелье')
        self.assertEqual(addon['new_ability'], 'Урон %damage%')
        self.assertEqual(addon['unreviewed'], 'Brand new power')
        report = json.loads((first / REPORT).read_text(encoding='utf-8'))
        self.assertIn({'key': 'unreviewed', 'status': 'missing', 'english': 'Brand new power'},
                      report['addon']['issues'])
        self.assertEqual(self._install(first)['state'], 'installed')
        state = game_status(self.archive, first)
        self.assertEqual(state['state'], 'installed')
        self.assertTrue(state['package_matches'])
        summary, detail = self._audit(first)
        self.assertTrue(summary['disk_verified'])
        self.assertEqual(summary['source_state'], 'fresh')
        self.assertEqual(summary['runtime_loading'], 'not_verified')
        self.assertEqual(summary['matching_keys'], summary['expected_keys'])
        self.assertTrue(detail['resources'][ADDON_RU]['bytes_match'])
        self.assertEqual((self.addon / addon_install.BACKUP).read_bytes(), self.original_russian)
        self._assert_original_core()

        # Simulate the next English patch and a reviewed dictionary update while
        # the previous translation is still installed. A bad baseline would
        # treat 'Урон %damage%' as official and discard the new reviewed effect.
        old_installed_russian = self.addon_ru.read_bytes()
        self.addon_english['new_ability'] = 'Damage %damage% and heal %heal%'
        self.addon_en.write_bytes(render(self.addon_english, 'english'))
        self.reference[SECTION]['new_ability'] = self.addon_english['new_ability']
        self.translations[SECTION]['new_ability'] = 'Наносит %damage% урона и лечит на %heal%'
        self._write_dictionaries()
        self.assertEqual(package_status(first, self.archive, vpk=True),
                         {'state': 'stale', 'changed_resources': [ADDON_EN]})
        second = self._build('updated-package')
        second_addon = parse((second / ADDON_TXT).read_bytes())[1]
        self.assertEqual(second_addon['new_ability'], 'Наносит %damage% урона и лечит на %heal%')
        self.assertEqual(second_addon['official'], 'Зелье')
        self.assertEqual(self.addon_ru.read_bytes(), old_installed_russian)
        self.assertEqual(verify(second)['source_sha256'][ADDON_RU],
                         manifest['source_sha256'][ADDON_RU])
        self.assertEqual(package_status(second, self.archive, vpk=True)['state'], 'fresh')
        self._remove()
        self._assert_removed(self.original_russian)
        # The same package built before removal must still be installable; the
        # original RU backup and restored RU are exactly the same baseline.
        self._install(second)
        self.assertEqual(parse(self.addon_ru.read_bytes())[1]['new_ability'],
                         'Наносит %damage% урона и лечит на %heal%')
        self.assertTrue(self._audit(second)[0]['disk_verified'])
        self._remove()
        self._assert_removed(self.original_russian)

    def test_steam_russian_update_is_reported_and_preserved_on_remove(self):
        folder = self._build()
        self._install(folder)
        # A Steam update may replace the loose file with new official content.
        # Preserve its exact bytes, including formatting, rather than restoring
        # an outdated backup just because our ownership marker still exists.
        updated_ru = render({'official': 'Новое официальное зелье',
                             'new_ability': 'Официальное описание'}) + b'\r\n// Steam update\r\n'
        self.addon_ru.write_bytes(updated_ru)
        state = game_status(self.archive, folder)
        self.assertEqual(state['state'], 'partial')
        self.assertEqual(state['addon']['state'], 'external_update')
        self.assertFalse(state['package_matches'])
        summary, detail = self._audit(folder)
        self.assertFalse(summary['disk_verified'])
        self.assertTrue(summary['archive_matches'])
        self.assertFalse(detail['resources'][ADDON_RU]['bytes_match'])
        self.assertEqual(self.addon_ru.read_bytes(), updated_ru)
        result = self._remove()
        self.assertTrue(result['addon']['preserved_external'])
        self._assert_removed(updated_ru)

    def test_interrupted_vpk_publication_can_remove_both_components(self):
        folder = self._build()
        original_link = os.link

        def fail_index_publication(source, destination, *args, **kwargs):
            if Path(destination) == self.target / INDEX:
                raise OSError('simulated VPK directory publication failure')
            return original_link(source, destination, *args, **kwargs)

        with patch('src.game_install.os.link', side_effect=fail_index_publication):
            with self.assertRaisesRegex(ValueError, 'Installation interrupted'):
                self._install(folder)
        self.assertTrue((self.target / CHUNK).is_file())
        self.assertFalse((self.target / INDEX).exists())
        state = game_status(self.archive)
        self.assertEqual(state['state'], 'partial')
        self.assertEqual(state['addon']['state'], 'installed')
        self.assertFalse(self._audit(folder)[0]['disk_verified'])
        self._remove()
        self._assert_removed(self.original_russian)

    def test_missing_addon_marker_cannot_report_success_or_change_files(self):
        folder = self._build()
        self._install(folder)
        marker = self.addon / addon_install.MARKER
        marker.unlink()
        installed_ru = self.addon_ru.read_bytes()
        original_backup = (self.addon / addon_install.BACKUP).read_bytes()
        state = game_status(self.archive, folder)
        self.assertEqual(state['state'], 'partial')
        self.assertFalse(state['package_matches'])
        summary, detail = self._audit(folder)
        self.assertFalse(summary['disk_verified'])
        self.assertIn('addon_error', detail)
        self.assertFalse(marker.exists())
        self.assertEqual(self.addon_ru.read_bytes(), installed_ru)
        self.assertEqual((self.addon / addon_install.BACKUP).read_bytes(), original_backup)
        self._assert_original_core()

    def test_base_only_package_cannot_hide_missing_required_addon_in_audit(self):
        folder = self._build()
        self._install(folder)
        legacy_source = self.root / 'base-source'
        legacy_source.mkdir()
        for name, entries, language in ((NAMES[0], self.core_english, 'english'),
                                         (NAMES[1], self.core_russian, 'russian')):
            (legacy_source / name).write_bytes(render(entries, language))
        legacy = self.root / 'base-only-package'
        package(legacy_source, legacy, english=self.english, russian=self.russian)
        self.assertEqual((legacy / INDEX).read_bytes(), (folder / INDEX).read_bytes())
        addon_install.deploy('remove', self.archive, dry_run=False, confirmed=True)
        summary, _ = self._audit(legacy)
        self.assertTrue(summary['archive_matches'])
        self.assertFalse(summary['disk_verified'])
        self.assertEqual(game_status(self.archive, legacy)['state'], 'partial')
        self._remove()
        self._assert_removed(self.original_russian)

    def test_final_install_check_catches_addon_change_during_vpk_publication(self):
        folder = self._build()
        original_link = os.link
        external = render({'official': 'Новое описание Steam'})

        def update_after_index(source, destination, *args, **kwargs):
            result = original_link(source, destination, *args, **kwargs)
            if Path(destination) == self.target / INDEX:
                self.addon_ru.write_bytes(external)
            return result

        with patch('src.game_install.os.link', side_effect=update_after_index):
            with self.assertRaisesRegex(ValueError, 'Installation interrupted'):
                self._install(folder)
        self.assertEqual(game_status(self.archive)['state'], 'partial')
        self._remove()
        self._assert_removed(external)


if __name__ == '__main__':
    unittest.main()
