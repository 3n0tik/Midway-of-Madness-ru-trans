#!/usr/bin/env python3
"""Build, verify and check freshness of an offline-only Russian language package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runtime import resource_root
ROOT = resource_root()

from scripts.build import NAMES, RESOURCES, merge_event, safe_output
from scripts.validate import load, unique
from src.vpk_reader import read_files
from src.vpk_writer import EVENT, SUBTITLES, ALLOWED, encode_package
from src.subtitles import EN as SUB_EN, RU as SUB_RU, build_subtitles
from src.dota_extras import EN as DOTA_EN, RU as DOTA_RU, collect_extras, EVENT_KEY
from src.keyvalues import parse, render
from src.quality import english_candidates, shared_candidates
from src.steam_locator import locate_archive
from src.addon_localization import (EN as ADDON_EN, RU as ADDON_RU,
                                    RU_NAME as ADDON_TXT, read_addon_inputs, build_addon,
                                    require_complete_sources)

INDEX = 'pak90_dir.vpk'
CHUNK = 'pak90_000.vpk'
MANIFEST = 'manifest.json'
REPORT = 'report.json'
TEMPLATE = 'subtitles_template.json'
EVENT_TXT = EVENT.rsplit('/', 1)[-1]
SUB_TXT = SUBTITLES.rsplit('/', 1)[-1]
REQUIRED = frozenset((INDEX, CHUNK, REPORT, EVENT_TXT))
OPTIONAL = frozenset((TEMPLATE, SUB_TXT, ADDON_TXT))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def json_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)+'\n').encode('utf-8')

def read_inputs(source, vpk, subtitles, dota_keys=False):
    required = list(RESOURCES)
    optional = []
    if dota_keys:
        required.extend((DOTA_EN, DOTA_RU))
    if subtitles:
        required.append(SUB_EN)
        optional.append(SUB_RU)
    if vpk:
        result = read_files(source, required, optional=optional)
    else:
        result = {}
        for key in required + optional:
            path = source/key.rsplit('/', 1)[-1]
            if key in optional and not path.exists():
                continue
            result[key] = path.read_bytes()
    result.update(read_addon_inputs(source, vpk=vpk))
    require_complete_sources(result[RESOURCES[0]], result)
    return result

def verify(folder):
    folder = Path(folder)
    manifest = json.loads((folder/MANIFEST).read_text(encoding='utf-8'),
                          object_pairs_hook=unique)
    if manifest.get('schema') not in (1, 2) or manifest.get('kind') != 'midway-ru-offline':
        raise ValueError('Unexpected package manifest')
    if 'dictionary_sha256' in manifest:
        hashes = manifest['dictionary_sha256']
        expected = {'english', 'russian'} | ({'subtitles'} if manifest['requested_subtitles'] else set())
        if (not isinstance(hashes, dict) or set(hashes) != expected
                or any(not isinstance(v, str) or len(v) != 64 or
                       any(c not in '0123456789abcdef' for c in v) for v in hashes.values())):
            raise ValueError('Invalid dictionary hashes')
    records = manifest['files']
    if not REQUIRED <= records.keys() or not records.keys() <= REQUIRED | OPTIONAL:
        raise ValueError('Unexpected manifest files')
    resources = manifest['resources']
    if not isinstance(resources, list) or not all(isinstance(p, str) for p in resources):
        raise ValueError('Invalid resource list')
    if EVENT not in resources or not set(resources) <= ALLOWED or len(set(resources)) != len(resources):
        raise ValueError('Unexpected package resources')
    if (SUBTITLES in resources) != (SUB_TXT in records):
        raise ValueError('Subtitle resource manifest mismatch')
    if manifest['requested_subtitles'] != (TEMPLATE in records):
        raise ValueError('Subtitle template manifest mismatch')
    has_addon = ADDON_TXT in records
    if has_addon != (manifest['schema'] == 2):
        raise ValueError('Addon package schema mismatch')
    if has_addon and not {ADDON_EN, ADDON_RU} <= manifest['source_sha256'].keys():
        raise ValueError('Addon source hashes are required')
    if has_addon:
        for key in (ADDON_EN, ADDON_RU):
            value = manifest['source_sha256'][key]
            if (not isinstance(value, str) or len(value) != 64
                    or any(char not in '0123456789abcdef' for char in value)):
                raise ValueError('Invalid addon source hash')
    payloads = {}
    for name, expected in records.items():
        data = (folder/name).read_bytes()
        if expected != {'size': len(data), 'sha256': digest(data)}:
            raise ValueError(f'SHA-256 or size mismatch: {name}')
        payloads[name] = data
    if has_addon:
        language, entries = parse(payloads[ADDON_TXT], source=ADDON_TXT)
        if language.lower() != 'russian' or not entries:
            raise ValueError('Invalid Russian addon localization')
    loose = {name: payloads[name.rsplit('/', 1)[-1]] for name in resources}
    if read_files(folder/INDEX, resources) != loose:
        raise ValueError('Archive resources differ from exported text')
    # Deterministic reconstruction detects extra resources, unexpected sections,
    # bad archive MD5 records, and any change to the directory or chunk.
    if encode_package(loose) != (payloads[INDEX], payloads[CHUNK]):
        raise ValueError('VPK structure or checksums differ from expected package')
    return manifest

def dictionary_hashes(english=ROOT/'localization/english.json',
                      russian=ROOT/'localization/translations.json',
                      subtitle_dictionary=ROOT/'localization/subtitles.json', *, subtitles=False):
    paths = {'english': english, 'russian': russian}
    if subtitles:
        paths['subtitles'] = subtitle_dictionary
    return {name: digest(Path(path).read_bytes()) for name, path in paths.items()}

def dictionary_status(folder, *, english=ROOT/'localization/english.json',
                      russian=ROOT/'localization/translations.json',
                      subtitle_dictionary=ROOT/'localization/subtitles.json'):
    manifest = verify(folder)
    previous = manifest.get('dictionary_sha256')
    if previous is None:
        return {'state': 'unknown', 'changed_dictionaries': [],
                'reason': 'Legacy package has no dictionary hashes; rebuild once.'}
    current = dictionary_hashes(english, russian, subtitle_dictionary,
                                subtitles=manifest['requested_subtitles'])
    changed = sorted(k for k in previous.keys() | current.keys()
                     if previous.get(k) != current.get(k))
    return {'state': 'stale' if changed else 'fresh', 'changed_dictionaries': changed}

def package(source, out, *, vpk=False, subtitles=False, dota_keys=False,
            english=ROOT/'localization/english.json',
            russian=ROOT/'localization/translations.json',
            subtitle_dictionary=ROOT/'localization/subtitles.json'):
    source, out = Path(source), Path(out)
    out = safe_output(out, source)
    dictionary_snapshot = dictionary_hashes(english, russian, subtitle_dictionary,
                                           subtitles=subtitles)
    raw = read_inputs(source, vpk, subtitles, dota_keys)
    event, report = merge_event(dict(zip(NAMES, (raw[p] for p in RESOURCES))),
                                Path(english), Path(russian))
    if dota_keys:
        _, merged = parse(event)
        en_db, ru_db = load(Path(english)), load(Path(russian))
        reference = {**en_db.get('dark_carnival_game_mode', {}), **en_db.get('dota', {})}
        translations = {**ru_db.get('dark_carnival_game_mode', {}), **ru_db.get('dota', {})}
        additions, extra_report = collect_extras(
            raw[DOTA_EN], raw[DOTA_RU], merged.keys(), reference, translations)
        merged.update(additions)
        event = render(merged)
        if parse(event) != ('russian', merged):
            raise ValueError('Shared event keys failed round-trip validation')
        report['dota_extras'] = extra_report
        report['output_keys'] = len(merged)
        report['output_sha256'] = digest(event)
    _, event_entries = parse(event)
    report['quality'] = {'latin_only': english_candidates(event_entries), 'shared_label_candidates': []}
    if dota_keys:
        try:
            report['quality']['shared_label_candidates'] = shared_candidates(raw[DOTA_EN], raw[DOTA_RU])
        except ValueError as error:
            report['quality']['shared_scan_error'] = str(error)
    resources = {EVENT: event}
    files = {EVENT_TXT: event}
    addon, addon_report = build_addon(raw, load(Path(english)), load(Path(russian)))
    if addon is not None:
        files[ADDON_TXT] = addon
        report['addon'] = addon_report
    if subtitles:
        payload, sub_report, template = build_subtitles(
            raw[SUB_EN], raw.get(SUB_RU), load(Path(subtitle_dictionary)))
        report['subtitles'] = sub_report
        files[TEMPLATE] = json_bytes(template)
        if payload is not None:
            _, subtitle_entries = parse(payload)
            report['quality']['subtitle_latin_only'] = english_candidates(subtitle_entries)
            resources[SUBTITLES] = payload
            files[SUB_TXT] = payload
    if dictionary_hashes(english, russian, subtitle_dictionary,
                         subtitles=subtitles) != dictionary_snapshot:
        raise ValueError('Dictionaries changed during build; retry')
    index, chunk = encode_package(resources)
    files.update({INDEX: index, CHUNK: chunk, REPORT: json_bytes(report)})
    manifest = {
        'schema': 2 if addon is not None else 1,
        'kind': 'midway-ru-offline', 'package_format': 'unsigned-vpk-v2',
        'requested_subtitles': subtitles, 'requested_dota_keys': dota_keys,
        'resources': sorted(resources),
        'dictionary_sha256': dictionary_snapshot,
        'source_sha256': {path: digest(data) for path, data in raw.items()},
        'files': {name: {'size': len(data), 'sha256': digest(data)}
                  for name, data in files.items()},
    }
    files[MANIFEST] = json_bytes(manifest)
    # Prepare and verify in a disposable external directory before publishing
    # to the requested new output directory. Never overwrite existing files.
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.midway-', dir=out.parent) as temp:
        stage = Path(temp)
        for name, data in files.items():
            (stage/name).write_bytes(data)
        verify(stage)
        out.mkdir(exist_ok=False)
        written = []
        try:
            for name in files:
                with (out/name).open('xb') as stream:
                    written.append(out/name)
                    stream.write(files[name])
            verify(out)
        except Exception:
            for path in written:
                path.unlink()
            if not any(out.iterdir()):
                out.rmdir()
            raise
    return manifest

def status(folder, source, *, vpk=False):
    manifest = verify(folder)
    current = read_inputs(Path(source), vpk, manifest['requested_subtitles'],
                          manifest.get('requested_dota_keys', False))
    hashes = {path: digest(data) for path, data in current.items()}
    old = manifest['source_sha256']
    changed = sorted(key for key in old.keys() | hashes.keys() if old.get(key) != hashes.get(key))
    return {'state': 'stale' if changed else 'fresh', 'changed_resources': changed}

def diagnose(source, *, vpk=False, subtitles=False, dota_keys=False):
    """Parse the selected resources independently; no output files are written."""
    raw = read_inputs(Path(source), vpk, subtitles, dota_keys)
    result = {}
    for path, data in raw.items():
        try:
            key_filter = EVENT_KEY.match if path in (DOTA_EN, DOTA_RU) else None
            language, entries = parse(data, source=path, key_filter=key_filter)
            result[path] = {'ok': True, 'language': language, 'keys': len(entries)}
        except ValueError as error:
            result[path] = {'ok': False, 'error': str(error)}
    return result

def source_args(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--vpk', type=Path, help='Read-only *_dir.vpk input')
    group.add_argument('--source-dir', type=Path, help='Directory with extracted texts')
    group.add_argument('--dota-path', type=Path, help='Dota 2 installation (or autodetect if omitted)')

def selected_source(args):
    if args.source_dir is not None:
        return args.source_dir, False
    if args.vpk is not None:
        return args.vpk, True
    return locate_archive(args.dota_path), True

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    make = commands.add_parser('build', help='Build only into a new external directory')
    source_args(make)
    make.add_argument('--out', required=True, type=Path)
    make.add_argument('--with-subtitles', action='store_true')
    make.add_argument('--with-dota-keys', action='store_true', help='Include missing event-only keys from shared dota resources')
    make.add_argument('--english', type=Path, default=ROOT/'localization/english.json')
    make.add_argument('--russian', type=Path, default=ROOT/'localization/translations.json')
    make.add_argument('--subtitle-dictionary', type=Path, default=ROOT/'localization/subtitles.json')
    check = commands.add_parser('verify', help='Verify generated package offline')
    check.add_argument('--package', required=True, type=Path)
    fresh = commands.add_parser('status', help='Compare package with current source texts')
    fresh.add_argument('--package', required=True, type=Path)
    source_args(fresh)
    dictionaries = commands.add_parser('dictionaries', help='Compare package with current local dictionaries')
    dictionaries.add_argument('--package', required=True, type=Path)
    dictionaries.add_argument('--english', type=Path, default=ROOT/'localization/english.json')
    dictionaries.add_argument('--russian', type=Path, default=ROOT/'localization/translations.json')
    dictionaries.add_argument('--subtitle-dictionary', type=Path, default=ROOT/'localization/subtitles.json')
    diagnostic = commands.add_parser('diagnose', help='Read-only resource parser diagnostics')
    source_args(diagnostic)
    diagnostic.add_argument('--with-subtitles', action='store_true')
    diagnostic.add_argument('--with-dota-keys', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'build':
            source, is_vpk = selected_source(args)
            result = package(source, args.out,
                             vpk=is_vpk, subtitles=args.with_subtitles, dota_keys=args.with_dota_keys,
                             english=args.english, russian=args.russian,
                             subtitle_dictionary=args.subtitle_dictionary)
            print(json.dumps({'output': str(args.out.resolve()),
                              'resources': result['resources'], 'verified': True}, ensure_ascii=False))
        elif args.command == 'verify':
            result = verify(args.package)
            print(json.dumps({'verified': True, 'resources': result['resources']}))
        elif args.command == 'dictionaries':
            result = dictionary_status(args.package, english=args.english, russian=args.russian,
                                       subtitle_dictionary=args.subtitle_dictionary)
            print(json.dumps(result, ensure_ascii=False))
            return 2 if result['state'] != 'fresh' else 0
        elif args.command == 'diagnose':
            source, is_vpk = selected_source(args)
            result = diagnose(source, vpk=is_vpk, subtitles=args.with_subtitles,
                              dota_keys=args.with_dota_keys)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1 if any(not entry['ok'] for entry in result.values()) else 0
        else:
            source, is_vpk = selected_source(args)
            result = status(args.package, source, vpk=is_vpk)
            print(json.dumps(result, ensure_ascii=False))
            return 2 if result['state'] == 'stale' else 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Package error: {error}\n')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
