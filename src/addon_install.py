"""Guarded lifecycle for the event's single loose Russian localization file.

This module deliberately has no package/installer imports: package building uses
``original_russian`` to distinguish our installed text from Valve's original.
Only the fixed addon TXT and this module's own backup/marker are ever changed.
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from uuid import uuid4

from .keyvalues import parse

EN_NAME = 'addon_english.txt'
RU_NAME = 'addon_russian.txt'
RELATIVE_DIR = Path('dota_addons/dark_carnival/resource')
MARKER = 'midway-ru-addon-owned.json'
BACKUP = 'midway-ru-addon-original.txt'
LOCK = '.midway-ru-addon.lock'
KIND = 'midway-ru-addon-install'
MAX_BYTES = 32 * 1024 * 1024
FIELDS = frozenset(('schema', 'kind', 'original_sha256', 'installed_sha256',
                    'english_sha256'))


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _exists(path):
    return os.path.lexists(path)


def _reject_links(path):
    # Same restrictions as sandbox_install.regular/reject_links, kept local to
    # avoid its dependency on scripts.package and a package-reading cycle.
    for part in (path, *path.parents):
        if _exists(part):
            info = part.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise ValueError(f'Symbolic link or reparse point refused: {part}')


def _regular(path):
    _reject_links(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES:
        raise ValueError(f'Expected regular, unlinked file: {path}')
    with path.open('rb') as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino) or opened.st_nlink != 1:
            raise ValueError(f'File changed while opening: {path}')
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f'File exceeds addon size limit: {path}')
    return data


def target_for(archive):
    """Return the fixed addon Russian TXT path; an older game may lack it."""
    archive = Path(os.path.abspath(archive))
    _reject_links(archive)
    if (archive.name.lower() != 'pak01_dir.vpk' or archive.parent.name.lower() != 'dota'
            or archive.parent.parent.name.lower() != 'game' or not archive.is_file()
            or archive.lstat().st_nlink != 1):
        raise ValueError('Select the original game/dota/pak01_dir.vpk')
    target = archive.parent.parent / RELATIVE_DIR / RU_NAME
    _reject_links(target)
    return target


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate addon marker key: {key}')
        result[key] = value
    return result


def _hash(value):
    return (isinstance(value, str) and len(value) == 64
            and all(c in '0123456789abcdef' for c in value))


def _record(raw):
    if len(raw) > 8192:
        raise ValueError('Invalid addon ownership marker')
    try:
        record = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError('Invalid addon ownership marker') from error
    if (not isinstance(record, dict) or set(record) != FIELDS
            or type(record['schema']) is not int or record['schema'] != 1
            or record['kind'] != KIND
            or any(not _hash(record[k]) for k in FIELDS - {'schema', 'kind'})):
        raise ValueError('Unknown addon ownership marker')
    return record


def _snapshot(archive):
    target = target_for(archive)
    paths = {name: target.parent / name for name in (RU_NAME, EN_NAME, MARKER, BACKUP)}
    data = {name: _regular(path) if _exists(path) else None for name, path in paths.items()}
    current, english = data[RU_NAME], data[EN_NAME]
    record = _record(data[MARKER]) if data[MARKER] is not None else None
    if record is None:
        if data[BACKUP] is not None:
            raise ValueError('Unowned addon backup exists; refusing to overwrite or remove it')
        state = 'not_installed'
    else:
        backup = data[BACKUP]
        current_hash = _digest(current) if current is not None else None
        if backup is None:
            # Removal may have restored the TXT and deleted the backup before
            # being interrupted while deleting the marker. It may also have
            # preserved Steam's replacement TXT. Both states permit only marker
            # cleanup; never restore a TXT without a validated original backup.
            if current_hash == record['original_sha256']:
                state = 'restored'
            elif current_hash != record['installed_sha256']:
                state = 'external_update'
            else:
                raise ValueError('Addon backup is missing; existing game text was preserved')
        else:
            if _digest(backup) != record['original_sha256']:
                raise ValueError('Addon backup hash mismatch; existing game text was preserved')
            if current_hash == record['installed_sha256']:
                state = 'installed'
            elif current_hash == record['original_sha256']:
                state = 'prepared'
            else:
                state = 'external_update'
    return {'target': target, 'data': data, 'record': record, 'state': state,
            'available': current is not None and english is not None}


def _public(snapshot):
    result = {'state': snapshot['state'], 'target': str(snapshot['target']),
              'available': snapshot['available']}
    if snapshot['record'] is not None:
        result.update(snapshot['record'])
        english = snapshot['data'][EN_NAME]
        result['english_changed'] = (english is None
                                     or _digest(english) != snapshot['record']['english_sha256'])
    return result


def status(archive):
    """Inspect fixed paths and validate ownership and backup without writing."""
    return _public(_snapshot(archive))


def original_russian(archive, current):
    """Use the verified original when rebuilding over our own installed TXT."""
    snapshot = _snapshot(archive)
    if snapshot['data'][RU_NAME] != current:
        raise ValueError('Addon Russian resource changed while reading; retry')
    if snapshot['state'] == 'installed':
        return snapshot['data'][BACKUP]
    return current


def _same(archive, expected):
    if _snapshot(archive) != expected:
        raise ValueError('Addon files changed during the operation; retry')


def _sync_directory(path):
    if os.name == 'nt':
        return
    descriptor = os.open(path, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _exclusive(path, data):
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    _sync_directory(path.parent)


@contextmanager
def _lock(folder):
    path = folder / LOCK
    token = ('Midway RU addon operation ' + uuid4().hex + '\n').encode('ascii')
    _exclusive(path, token)
    try:
        yield
    finally:
        if _regular(path) != token:
            raise ValueError('Addon lock changed; it was not removed')
        path.unlink()


def _replace(target, data, check):
    """Stage and fsync bytes, then recheck the preimage immediately before rename."""
    descriptor, name = tempfile.mkstemp(prefix='.midway-ru-addon-', suffix='.tmp',
                                         dir=target.parent)
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        check()
        os.replace(temporary, target)
        _sync_directory(target.parent)
        if _regular(target) != data:
            raise ValueError('Addon resource changed after publication; ownership backup retained')
    finally:
        if _exists(temporary):
            temporary.unlink()


def _prepare(action, archive, payload, expected_en, expected_ru):
    if action not in ('install', 'remove'):
        raise ValueError('Unknown addon operation')
    snapshot = _snapshot(archive)
    if action == 'remove':
        if payload is not None:
            raise ValueError('Addon removal does not accept a payload')
        return snapshot
    if not snapshot['available']:
        raise ValueError('Original addon_english.txt and addon_russian.txt are required')
    if not _hash(expected_en) or not _hash(expected_ru):
        raise ValueError('Expected addon source SHA-256 hashes are required')
    if not isinstance(payload, bytes) or not payload or len(payload) > MAX_BYTES:
        raise ValueError('Invalid addon payload')
    language, entries = parse(payload, source=RU_NAME)
    if language.lower() != 'russian' or not entries:
        raise ValueError('Expected nonempty Russian addon localization')
    if _digest(snapshot['data'][EN_NAME]) != expected_en:
        raise ValueError('Addon English source changed; rebuild before installing')
    state, record = snapshot['state'], snapshot['record']
    if state == 'installed':
        if (record['original_sha256'] != expected_ru
                or record['english_sha256'] != expected_en
                or snapshot['data'][RU_NAME] != payload):
            raise ValueError('A different addon translation is installed; remove it before installing')
    elif state in ('external_update', 'restored'):
        raise ValueError('Previous addon metadata remains; remove it before installing')
    elif _digest(snapshot['data'][RU_NAME]) != expected_ru:
        raise ValueError('Addon Russian source changed; rebuild before installing')
    if state == 'prepared' and (record['original_sha256'] != expected_ru
                                or record['english_sha256'] != expected_en
                                or record['installed_sha256'] != _digest(payload)):
        raise ValueError('A different addon installation is prepared; remove it before installing')
    return snapshot


def _cleanup(snapshot):
    """Remove only the exact validated bookkeeping files from this snapshot."""
    folder = snapshot['target'].parent
    for name in (BACKUP, MARKER):
        expected = snapshot['data'][name]
        if expected is not None:
            if _regular(folder / name) != expected:
                raise ValueError('Addon ownership files changed during cleanup')
            (folder / name).unlink()
            _sync_directory(folder)


def deploy(action, archive, payload=None, *, expected_english_sha256=None,
           expected_russian_sha256=None, dry_run=True, confirmed=False):
    """Plan/apply an install or restore, guarding both original source hashes.

    A repeated identical installation is unchanged. An interrupted prepared
    installation may be resumed with the identical payload. For a different
    package, remove the previous owned installation first. When Steam or another
    actor replaced the Russian TXT, removal preserves that current file.
    """
    before = _prepare(action, archive, payload, expected_english_sha256,
                      expected_russian_sha256)
    result = {'state': 'planned', 'action': action, 'target': str(before['target']),
              'current_state': before['state'], 'dry_run': dry_run,
              'preserved_external': before['state'] == 'external_update'}
    if action == 'remove' and before['state'] == 'not_installed':
        return {**result, 'state': 'not_installed'}
    if dry_run:
        return result
    if not confirmed:
        raise ValueError('Explicit confirmation required: close Dota 2 before changing the addon TXT')
    with _lock(before['target'].parent):
        _same(archive, before)
        target = before['target']
        if action == 'install':
            if before['state'] == 'installed':
                return {**result, 'state': 'unchanged', 'installed_sha256': _digest(payload)}
            if before['state'] == 'not_installed':
                record = {'schema': 1, 'kind': KIND,
                          'original_sha256': expected_russian_sha256,
                          'installed_sha256': _digest(payload),
                          'english_sha256': expected_english_sha256}
                # Claim ownership before backup creation so an interruption in
                # between leaves a recognizable marker with unchanged original
                # TXT. Both files must be durable and verified before publication.
                marker = (json.dumps(record, sort_keys=True, indent=2) + '\n').encode('utf-8')
                _exclusive(target.parent / MARKER, marker)
                _exclusive(target.parent / BACKUP, before['data'][RU_NAME])
            prepared = _prepare(action, archive, payload, expected_english_sha256,
                                expected_russian_sha256)
            if prepared['state'] == 'installed':
                # Even an identical payload needs a verified ownership record,
                # so the parent installation can require this addon component.
                return {**result, 'state': 'installed', 'installed_sha256': _digest(payload)}
            if prepared['state'] != 'prepared':
                raise ValueError('Addon preimage changed before publication; backup retained')
            _replace(target, payload, lambda: _same(archive, prepared))
            return {**result, 'state': 'installed', 'installed_sha256': _digest(payload)}
        if before['state'] == 'installed':
            # A changed EN source requires a rebuilt package, but is no reason
            # to retain our old RU text when the user explicitly removes it.
            if before['data'][RU_NAME] == before['data'][BACKUP]:
                cleaned = before
            else:
                _replace(target, before['data'][BACKUP], lambda: _same(archive, before))
                cleaned = _snapshot(archive)
                if cleaned['state'] != 'prepared':
                    raise ValueError('Addon changed after restoration; backup retained')
        else:
            cleaned = before
        _same(archive, cleaned)
        _cleanup(cleaned)
        return {**result, 'state': 'removed'}
