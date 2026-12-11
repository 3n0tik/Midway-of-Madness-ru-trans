import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src import addon_install as addon
from src.keyvalues import render


def sha(data):
    return hashlib.sha256(data).hexdigest()


class AddonInstallationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.archive = self.root / 'game/dota/pak01_dir.vpk'
        self.archive.parent.mkdir(parents=True)
        self.archive.write_bytes(b'Original Valve archive; never modify')
        self.target = self.root / 'game' / addon.RELATIVE_DIR / addon.RU_NAME
        self.target.parent.mkdir(parents=True)
        self.en_path = self.target.with_name(addon.EN_NAME)
        self.english = render({'new': 'New souvenir', 'official': 'Official text'}, 'english')
        self.original = render({'new': 'New souvenir', 'official': 'Текст Valve'})
        self.payload = render({'new': 'Новый сувенир', 'official': 'Текст Valve'})
        self.en_path.write_bytes(self.english)
        self.target.write_bytes(self.original)
        self.backup = self.target.with_name(addon.BACKUP)
        self.marker = self.target.with_name(addon.MARKER)

    def install(self, **kwargs):
        values = {'expected_english_sha256': sha(self.english),
                  'expected_russian_sha256': sha(self.original),
                  'dry_run': False, 'confirmed': True}
        values.update(kwargs)
        return addon.deploy('install', self.archive, self.payload, **values)

    def remove(self, **kwargs):
        values = {'dry_run': False, 'confirmed': True}
        values.update(kwargs)
        return addon.deploy('remove', self.archive, **values)

    def test_lifecycle_preserves_exact_original_and_archive(self):
        archive_before = self.archive.read_bytes()
        self.assertEqual(addon.status(self.archive)['state'], 'not_installed')
        self.assertEqual(self.install(dry_run=True)['state'], 'planned')
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.backup.exists())
        self.assertEqual(self.install()['state'], 'installed')
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(addon.original_russian(self.archive, self.payload), self.original)
        current = addon.status(self.archive)
        self.assertEqual(current['state'], 'installed')
        self.assertEqual(current['installed_sha256'], sha(self.payload))
        self.assertFalse(current['english_changed'])
        self.assertEqual(self.install()['state'], 'unchanged')
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(self.remove(dry_run=True)['state'], 'planned')
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.assertEqual(self.remove()['state'], 'removed')
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.backup.exists())
        self.assertEqual(self.archive.read_bytes(), archive_before)
        self.assertEqual(self.remove()['state'], 'not_installed')

    def test_absent_old_game_addon_is_read_only_not_installed(self):
        self.target.unlink()
        self.en_path.unlink()
        self.target.parent.rmdir()
        self.assertFalse(addon.status(self.archive)['available'])
        self.assertEqual(self.remove()['state'], 'not_installed')
        self.assertFalse(self.target.parent.exists())
        with self.assertRaisesRegex(ValueError, 'required'):
            self.install()
        self.assertFalse(self.target.parent.exists())

    def test_source_hash_mismatch_never_creates_bookkeeping(self):
        for field in ('expected_english_sha256', 'expected_russian_sha256'):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'changed'):
                self.install(**{field: '0' * 64})
            self.assertEqual(self.target.read_bytes(), self.original)
            self.assertFalse(self.backup.exists())
            self.assertFalse(self.marker.exists())

    def test_confirmation_and_payload_language(self):
        with self.assertRaisesRegex(ValueError, 'confirmation'):
            self.install(confirmed=False)
        self.payload = render({'new': 'English'}, 'english')
        with self.assertRaisesRegex(ValueError, 'Russian'):
            self.install()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.backup.exists())

    def test_different_installed_payload_requires_remove(self):
        self.install()
        previous = self.payload
        self.payload = render({'new': 'Другой перевод', 'official': 'Текст Valve'})
        with self.assertRaisesRegex(ValueError, 'different addon translation'):
            self.install()
        self.assertEqual(self.target.read_bytes(), previous)
        self.assertEqual(self.backup.read_bytes(), self.original)

    def test_identical_payload_still_has_complete_ownership_lifecycle(self):
        self.payload = self.original
        self.assertEqual(self.install()['state'], 'installed')
        self.assertEqual(addon.status(self.archive)['state'], 'installed')
        record = json.loads(self.marker.read_text())
        self.assertEqual(record['original_sha256'], record['installed_sha256'])
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(self.install()['state'], 'unchanged')
        with patch.object(addon.os, 'replace', side_effect=AssertionError('no TXT write needed')):
            self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.marker.exists())
        self.assertFalse(self.backup.exists())

    def test_new_valve_russian_is_preserved_and_becomes_build_baseline(self):
        self.install()
        updated = render({'new': 'Новый перевод Valve', 'official': 'Текст Valve'})
        self.target.write_bytes(updated)
        self.en_path.write_bytes(render({'new': 'Updated souvenir'}, 'english'))
        self.assertEqual(addon.status(self.archive)['state'], 'external_update')
        self.assertEqual(addon.original_russian(self.archive, updated), updated)
        result = self.remove()
        self.assertTrue(result['preserved_external'])
        self.assertEqual(self.target.read_bytes(), updated)
        self.assertFalse(self.backup.exists())
        self.assertFalse(self.marker.exists())

    def test_changed_english_forces_rebuild_but_owned_russian_can_be_restored(self):
        self.install()
        self.en_path.write_bytes(render({'new': 'Changed EN'}, 'english'))
        self.assertTrue(addon.status(self.archive)['english_changed'])
        with self.assertRaisesRegex(ValueError, 'English source changed'):
            self.install()
        self.assertEqual(addon.original_russian(self.archive, self.payload), self.original)
        self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_corrupt_backup_blocks_restore_and_baseline_read(self):
        self.install()
        self.backup.write_bytes(b'corrupt backup')
        for operation in (lambda: addon.status(self.archive), self.remove,
                          lambda: addon.original_russian(self.archive, self.payload)):
            with self.assertRaisesRegex(ValueError, 'backup hash mismatch'):
                operation()
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.assertEqual(self.backup.read_bytes(), b'corrupt backup')
        self.assertTrue(self.marker.exists())

    def test_missing_backup_does_not_restore_or_accept_installed_text_as_official(self):
        self.install()
        self.backup.unlink()
        with self.assertRaisesRegex(ValueError, 'backup is missing'):
            self.remove()
        with self.assertRaisesRegex(ValueError, 'backup is missing'):
            addon.original_russian(self.archive, self.payload)
        self.assertEqual(self.target.read_bytes(), self.payload)

    def test_foreign_backup_and_marker_are_never_replaced(self):
        for name, value in ((addon.BACKUP, b'foreign backup'),
                            (addon.MARKER, b'{"kind":"foreign"}')):
            path = self.target.with_name(name)
            with self.subTest(name=name):
                path.write_bytes(value)
                for operation in (self.install, self.remove):
                    with self.assertRaises(ValueError):
                        operation()
                self.assertEqual(path.read_bytes(), value)
                self.assertEqual(self.target.read_bytes(), self.original)
                path.unlink()

    def test_duplicate_marker_fields_refused(self):
        self.install()
        text = self.marker.read_text()
        self.marker.write_text(text.replace('"schema": 1', '"schema": 1, "schema": 1'))
        with self.assertRaisesRegex(ValueError, 'Duplicate addon marker'):
            self.remove()
        self.assertEqual(self.target.read_bytes(), self.payload)

    def test_failed_publication_is_prepared_and_can_resume(self):
        with patch.object(addon.os, 'replace', side_effect=OSError('publish interrupted')):
            with self.assertRaisesRegex(OSError, 'publish interrupted'):
                self.install()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(addon.status(self.archive)['state'], 'prepared')
        self.assertEqual(self.install()['state'], 'installed')
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_prepared_installation_can_be_removed_without_writing_target(self):
        with patch.object(addon.os, 'replace', side_effect=OSError('interrupted')):
            with self.assertRaises(OSError):
                self.install()
        with patch.object(addon.os, 'replace', side_effect=AssertionError('must not replace')):
            self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.backup.exists())
        self.assertFalse(self.marker.exists())

    def test_interruption_after_restore_can_finish_marker_cleanup(self):
        self.install()
        unlink = Path.unlink

        def interrupt_marker(path, *args, **kwargs):
            if path == self.marker:
                raise OSError('cleanup interrupted')
            return unlink(path, *args, **kwargs)

        with patch.object(Path, 'unlink', interrupt_marker):
            with self.assertRaisesRegex(OSError, 'cleanup interrupted'):
                self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.backup.exists())
        self.assertEqual(addon.status(self.archive)['state'], 'restored')
        self.remove()
        self.assertFalse(self.marker.exists())

    def test_interruption_before_backup_creation_leaves_recoverable_marker(self):
        exclusive = addon._exclusive

        def stop_before_backup(path, data):
            if path == self.backup:
                raise OSError('backup creation interrupted')
            return exclusive(path, data)

        with patch.object(addon, '_exclusive', stop_before_backup):
            with self.assertRaisesRegex(OSError, 'backup creation interrupted'):
                self.install()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.assertFalse(self.backup.exists())
        self.assertEqual(addon.status(self.archive)['state'], 'restored')
        with patch.object(addon.os, 'replace', side_effect=AssertionError('must not restore')):
            self.remove()
        self.assertFalse(self.marker.exists())

    def test_interrupted_external_update_cleanup_preserves_new_valve_text(self):
        self.install()
        updated = render({'new': 'Новый текст Valve'})
        self.target.write_bytes(updated)
        unlink = Path.unlink

        def stop_before_marker_cleanup(path, *args, **kwargs):
            if path == self.marker:
                raise OSError('external cleanup interrupted')
            return unlink(path, *args, **kwargs)

        with patch.object(Path, 'unlink', stop_before_marker_cleanup):
            with self.assertRaisesRegex(OSError, 'external cleanup interrupted'):
                self.remove()
        self.assertFalse(self.backup.exists())
        self.assertEqual(addon.status(self.archive)['state'], 'external_update')
        self.assertEqual(addon.original_russian(self.archive, updated), updated)
        with patch.object(addon.os, 'replace', side_effect=AssertionError('must not restore')):
            self.assertTrue(self.remove()['preserved_external'])
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.target.read_bytes(), updated)

    def test_failed_restore_retains_installed_text_and_original_backup(self):
        self.install()
        with patch.object(addon.os, 'replace', side_effect=OSError('restore interrupted')):
            with self.assertRaises(OSError):
                self.remove()
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(addon.status(self.archive)['state'], 'installed')
        self.remove()
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_update_between_staging_and_replace_is_preserved(self):
        publish = addon._replace
        updated = render({'new': 'Steam updated this file'})

        def update_before_check(target, data, check):
            target.write_bytes(updated)
            return publish(target, data, check)

        with patch.object(addon, '_replace', update_before_check):
            with self.assertRaisesRegex(ValueError, 'changed during'):
                self.install()
        self.assertEqual(self.target.read_bytes(), updated)
        self.assertEqual(self.backup.read_bytes(), self.original)
        self.assertEqual(addon.status(self.archive)['state'], 'external_update')
        self.assertTrue(self.remove()['preserved_external'])
        self.assertEqual(self.target.read_bytes(), updated)

    def test_english_update_between_staging_and_replace_refuses_write(self):
        publish = addon._replace

        def update_before_check(target, data, check):
            self.en_path.write_bytes(render({'new': 'Steam EN update'}, 'english'))
            return publish(target, data, check)

        with patch.object(addon, '_replace', update_before_check):
            with self.assertRaisesRegex(ValueError, 'changed during'):
                self.install()
        self.assertEqual(self.target.read_bytes(), self.original)
        self.remove()

    def test_exclusive_lock_refuses_concurrent_operation(self):
        lock = self.target.with_name(addon.LOCK)
        lock.write_bytes(b'other operation')
        with self.assertRaises(FileExistsError):
            self.install()
        self.assertEqual(lock.read_bytes(), b'other operation')
        self.assertEqual(self.target.read_bytes(), self.original)

    def test_linked_source_refused(self):
        external = self.root / 'external.txt'
        external.write_bytes(self.original)
        self.target.unlink()
        os.link(external, self.target)
        with self.assertRaisesRegex(ValueError, 'unlinked'):
            self.install()
        self.assertEqual(external.read_bytes(), self.original)

    def test_linked_backup_refused(self):
        self.install()
        outside = self.root / 'linked-backup.txt'
        os.link(self.backup, outside)
        with self.assertRaisesRegex(ValueError, 'unlinked'):
            self.remove()
        self.assertEqual(self.target.read_bytes(), self.payload)
        self.assertEqual(outside.read_bytes(), self.original)

    def test_symlinked_resource_directory_refused(self):
        resource = self.target.parent
        actual = resource.with_name('resource-actual')
        resource.rename(actual)
        try:
            resource.symlink_to(actual, target_is_directory=True)
        except OSError as error:
            self.skipTest(f'Symlinks not available: {error}')
        with self.assertRaisesRegex(ValueError, 'link or reparse'):
            self.install()
        self.assertEqual((actual / addon.RU_NAME).read_bytes(), self.original)

    def test_read_original_rejects_stale_callers_snapshot(self):
        with self.assertRaisesRegex(ValueError, 'changed while reading'):
            addon.original_russian(self.archive, b'old bytes')


if __name__ == '__main__':
    unittest.main()
