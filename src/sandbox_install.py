"""Test deployment manager; never targets a real game directory.

A dedicated sandbox contains a verified copy of the complete built package.
Install/update/remove operate only on that managed directory. Not a game
installer; no Steam settings, registry writes, process access or launch flags.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import os
import stat
import tempfile

from scripts.package import verify, MANIFEST, digest, json_bytes
from scripts.validate import unique

MARKER = 'midway-test-install.json'
KIND = 'midway-ru-test-deployment'
FORBIDDEN = {'steam', 'steamapps', 'dota 2 beta', 'dota_russian', 'game', 'dota'}

def exists(path):
    return os.path.lexists(path)

def reject_links(path):
    for part in (path, *path.parents):
        if not exists(part):
            continue
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
            raise ValueError(f'Symbolic link or reparse point refused: {part}')

def safe_target(path):
    path = Path(os.path.abspath(path))
    reject_links(path)
    if path.name.lower() != 'midwayinstalltest':
        raise ValueError('Sandbox directory must be named MidwayInstallTest')
    if not path.parent.is_dir():
        raise ValueError('Sandbox parent must already exist')
    if any(part.lower() in FORBIDDEN for part in path.parts):
        raise ValueError('Game/Steam directories are not allowed')
    for part in path.parents:
        if any(exists(part / marker) for marker in
               ('gameinfo.gi', 'pak01_dir.vpk', 'game/dota/pak01_dir.vpk',
                'steamapps/common/dota 2 beta/game/dota/pak01_dir.vpk')):
            raise ValueError(f'Game/Steam installation detected: {part}')
    return path

def regular(path):
    reject_links(path)
    if not path.is_file() or path.lstat().st_nlink != 1:
        raise ValueError(f'Expected regular, unlinked file: {path}')
    return path.read_bytes()

def package_snapshot(folder):
    folder = Path(os.path.abspath(folder))
    reject_links(folder)
    if not folder.is_dir():
        raise ValueError('Package directory not found')
    raw_manifest = regular(folder/MANIFEST)
    manifest = json.loads(raw_manifest.decode('utf-8'), object_pairs_hook=unique)
    # Validate paths before touching paths from a manifest.
    from scripts.package import REQUIRED, OPTIONAL
    names = set(manifest['files'])
    if not REQUIRED <= names or not names <= REQUIRED | OPTIONAL:
        raise ValueError('Unexpected package files')
    payloads = {name: regular(folder/name) for name in sorted(names)}
    payloads[MANIFEST] = raw_manifest
    # Check the snapshot against the manifest and verify the actual VPK.
    for name in names:
        data = payloads[name]
        if manifest['files'][name] != {'size': len(data), 'sha256': digest(data)}:
            raise ValueError(f'Package hash mismatch: {name}')
    if verify(folder) != manifest:
        raise ValueError('Package changed while being read')
    return manifest, payloads

def marker_for(payloads):
    return {'schema': 1, 'kind': KIND,
            'manifest_sha256': digest(payloads[MANIFEST])}

def inspect(target):
    if not exists(target):
        return None
    reject_links(target)
    if not target.is_dir():
        raise ValueError('Sandbox path is not a directory')
    if not exists(target/MARKER):
        raise ValueError('Unmanaged directory: will not overwrite or remove')
    marker = json.loads(regular(target/MARKER).decode('utf-8'), object_pairs_hook=unique)
    manifest, payloads = package_snapshot(target)
    if marker != marker_for(payloads):
        raise ValueError('Ownership marker does not match package')
    expected = set(payloads) | {MARKER}
    if {p.name for p in target.iterdir()} != expected:
        raise ValueError('Unexpected files in sandbox; refusing to modify it')
    return manifest, payloads

def status(target, package=None):
    target = safe_target(target)
    current = inspect(target)
    if current is None:
        return {'state': 'not_installed', 'target': str(target)}
    manifest, payloads = current
    result = {'state': 'installed', 'target': str(target),
              'resources': manifest['resources'],
              'manifest_sha256': digest(payloads[MANIFEST])}
    if package is not None:
        _, proposed = package_snapshot(package)
        result['package_matches'] = payloads == proposed
        if not result['package_matches']:
            result['state'] = 'update_available'
    return result

def plan(action, target, package=None):
    target = safe_target(target)
    if action not in ('install', 'update', 'remove'):
        raise ValueError('Unknown deployment action')
    current = inspect(target)
    if action == 'install' and current is not None:
        raise ValueError('Already installed; use update')
    if action == 'update' and current is None:
        raise ValueError('Not installed; use install')
    proposed = None
    if action in ('install', 'update'):
        if package is None:
            raise ValueError('Package is required')
        source = Path(os.path.abspath(package))
        if source == target or source.is_relative_to(target) or target.is_relative_to(source):
            raise ValueError('Package and sandbox must be separate directories')
        proposed = package_snapshot(source)
    elif package is not None:
        raise ValueError('Remove does not accept a package')
    return target, current, proposed

@contextmanager
def lock(target):
    name = target.parent / ('.' + target.name + '.midway.lock')
    with name.open('x', encoding='utf-8') as stream:
        stream.write('Test deployment in progress\n')
    try:
        yield
    finally:
        name.unlink()

def stage_package(folder, snapshot):
    _, payloads = snapshot
    for name, data in payloads.items():
        with (folder/name).open('xb') as stream:
            stream.write(data)
    with (folder/MARKER).open('xb') as stream:
        stream.write(json_bytes(marker_for(payloads)))
    if inspect(folder) != snapshot:
        raise ValueError('Staged package differs from input snapshot')

def clean_owned(folder):
    # Never recursively delete an arbitrary directory.
    current = inspect(folder)
    if current is None:
        return
    _, payloads = current
    for name in payloads:
        (folder/name).unlink()
    (folder/MARKER).unlink()
    folder.rmdir()

def deploy(action, target, package=None, *, dry_run=False):
    target, current, proposed = plan(action, target, package)
    result = {'action': action, 'target': str(target), 'dry_run': dry_run}
    if dry_run:
        result['state'] = 'planned'
        result['files'] = sorted((proposed or current or ({}, {}))[1])
        return result
    if action == 'remove' and current is None:
        return dict(result, state='not_installed')
    with lock(target):
        # Recheck after acquiring the cooperative lock.
        target, latest, new = plan(action, target, package)
        if latest != current or new != proposed:
            raise ValueError('Package or sandbox changed; retry')
        if action == 'update' and current == proposed:
            return dict(result, state='unchanged')
        # All operations are within the sandbox parent. Keep a recoverable
        # backup if a rename or cleanup fails; do not silently discard it.
        stage = Path(tempfile.mkdtemp(prefix='.midway-stage-', dir=target.parent))
        backup = stage/'previous'
        incoming = stage/'incoming'
        try:
            if proposed is not None:
                incoming.mkdir()
                stage_package(incoming, proposed)
            if current is not None:
                target.rename(backup)
            try:
                if proposed is not None:
                    if exists(target):
                        raise ValueError('Destination appeared during deployment')
                    incoming.rename(target)
                    if inspect(target) != proposed:
                        raise ValueError('Deployed package failed verification')
            except Exception:
                # Restore old deployment if the new one was not published.
                # If a new target exists, leave both for manual inspection.
                if exists(backup) and not exists(target):
                    backup.rename(target)
                raise
            if exists(backup):
                clean_owned(backup)
            return dict(result, state='removed' if action == 'remove' else 'installed')
        except Exception as error:
            if exists(backup) or exists(incoming):
                raise ValueError(f'{error}; recovery files retained at {stage}') from error
            raise
        finally:
            if not any(stage.iterdir()):
                stage.rmdir()
