"""Experimental additive language deployment. Never changes originals or settings."""
import json
from pathlib import Path
import tempfile
import os

from scripts.package import INDEX, CHUNK, digest, json_bytes, status as source_status
from scripts.validate import unique
from src.sandbox_install import package_snapshot, reject_links, regular, exists
from src.vpk_writer import EVENT, SUBTITLES, encode_package

MARKER = 'midway-ru-owned.json'
NAMES = (CHUNK, INDEX)
KIND = 'midway-ru-language-install'

def target_for(archive):
    archive = Path(os.path.abspath(archive))
    reject_links(archive)
    if (archive.name.lower() != 'pak01_dir.vpk' or archive.parent.name.lower() != 'dota'
            or archive.parent.parent.name.lower() != 'game' or not archive.is_file()):
        raise ValueError('Select the original game/dota/pak01_dir.vpk')
    target = archive.parent.parent/'dota_russian'
    reject_links(target)
    if not target.is_dir():
        raise ValueError('Existing dota_russian directory required; use normal in-game language settings')
    return archive, target

def files_state(target):
    marker = target/MARKER
    present = [name for name in NAMES if exists(target/name)]
    if not exists(marker):
        return ('conflict' if present else 'not_installed'), None
    record = json.loads(regular(marker).decode('utf-8'), object_pairs_hook=unique)
    if (not isinstance(record, dict) or record.get('schema') != 1
            or record.get('kind') != KIND or set(record.get('files', {})) != set(NAMES)):
        raise ValueError('Unknown ownership marker')
    for name in NAMES:
        value = record['files'][name]
        if (not isinstance(value, str) or len(value) != 64
                or any(c not in '0123456789abcdef' for c in value)):
            raise ValueError('Invalid ownership hash')
    for name in present:
        if digest(regular(target/name)) != record['files'][name]:
            return 'modified', record
    return ('installed' if len(present) == 2 else 'partial'), record

def game_status(archive, folder=None):
    _, target = target_for(archive)
    state, record = files_state(target)
    result = {'state': state, 'target': str(target)}
    if state == 'installed' and folder is not None:
        _, payloads = package_snapshot(folder)
        result['package_matches'] = all(digest(payloads[name]) == record['files'][name] for name in NAMES)
    return result

def deploy_game(action, archive, folder=None, *, dry_run=True, confirmed=False):
    archive, target = target_for(archive)
    if action not in ('install', 'remove'):
        raise ValueError('Unknown game operation')
    state, record = files_state(target)
    payload = None
    if action == 'install':
        if state != 'not_installed':
            raise ValueError(f'Game destination is {state}; remove owned files first')
        if folder is None:
            raise ValueError('Build a verified package first')
        folder = Path(folder)
        manifest, data = package_snapshot(folder)
        if set(manifest['resources']) - {EVENT, SUBTITLES}:
            raise ValueError('Only event localization and subtitles allowed')
        loose = {r: data[r.rsplit('/',1)[-1]] for r in manifest['resources']}
        if encode_package(loose) != (data[INDEX], data[CHUNK]):
            raise ValueError('Package snapshot is not a verified text-only archive')
        if source_status(folder, archive, vpk=True)['state'] != 'fresh':
            raise ValueError('Game resources changed; rebuild before installing')
        payload = {name: data[name] for name in NAMES}
        record = {'schema': 1, 'kind': KIND,
                  'files': {name: digest(raw) for name, raw in payload.items()}}
    else:
        if state == 'not_installed':
            return {'state': state, 'target': str(target), 'dry_run': dry_run}
        if state not in ('installed','partial'):
            raise ValueError('Foreign or modified files: refusing removal')
    if dry_run:
        return {'state':'planned', 'action':action, 'target':str(target),
                'files':list(NAMES), 'dry_run':True}
    if not confirmed:
        raise ValueError('Explicit confirmation required: game closed, compatibility not confirmed')
    # Cooperative lock only. Do not modify process, launch options or Steam.
    lock = target/'.midway-ru.lock'
    with lock.open('xb') as stream:
        stream.write(b'Midway RU\n')
    try:
        latest_state, latest_record = files_state(target)
        if latest_state != state or (action == 'remove' and latest_record != record):
            raise ValueError('Destination changed; retry')
        if action == 'install':
            # Record ownership before publication so a partial install can be
            # identified. Publish chunk first and directory last, never overwrite.
            with (target/MARKER).open('xb') as stream:
                stream.write(json_bytes(record))
            try:
                with tempfile.TemporaryDirectory(prefix='.midway-stage-', dir=target) as temp:
                    for name in NAMES:
                        staged = Path(temp)/name
                        staged.write_bytes(payload[name])
                        # Link is exclusive and publishes a complete file at once.
                        # Removing the staging link restores st_nlink == 1.
                        os.link(staged, target/name)
                        staged.unlink()
                if files_state(target)[0] != 'installed':
                    raise ValueError('Installed files failed verification')
            except Exception:
                # Leave marker for safe recovery. No deletion of unowned files.
                raise ValueError('Installation interrupted; use status/remove to recover owned files')
        else:
            # Remove index before chunk; never delete a foreign or changed file.
            for name in reversed(NAMES):
                path = target/name
                if exists(path):
                    if digest(regular(path)) != record['files'][name]:
                        raise ValueError('File changed during removal')
                    path.unlink()
            (target/MARKER).unlink()
        return {'state':'installed' if action == 'install' else 'removed',
                'target':str(target), 'dry_run':False}
    finally:
        lock.unlink()
