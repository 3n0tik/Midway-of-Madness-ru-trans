"""Read-only comparison of the installed language archives with the verified build."""
from datetime import datetime
import json
from pathlib import Path
from uuid import uuid4

from scripts.build import RESOURCES
from scripts.package import INDEX, CHUNK, digest, read_inputs, dictionary_status
from src.dota_extras import EN as DOTA_EN, RU as DOTA_RU, EVENT_KEY
from src.game_install import target_for, files_state
from src.keyvalues import parse
from src.localization import compatible
from src.quality import english_candidates
from src.sandbox_install import package_snapshot, regular
from src.subtitles import EN as SUB_EN, RU as SUB_RU
from src.vpk_reader import read_files
from src.vpk_writer import EVENT, SUBTITLES, encode_package
from src.addon_localization import EN as ADDON_EN, RU as ADDON_RU, RU_NAME as ADDON_TXT
from src import addon_install

def compare_entries(expected, actual, original_en=None, original_ru=None):
    original_en = original_en or {}
    original_ru = original_ru or {}
    common = expected.keys() & actual.keys()
    different = [{'key': key, 'expected': expected[key], 'installed': actual[key]}
                 for key in sorted(common) if expected[key] != actual[key]]
    return {
        'expected_keys': len(expected), 'installed_keys': len(actual),
        'matching_keys': len(common) - len(different),
        'missing_keys': sorted(expected.keys() - actual.keys()),
        'unexpected_keys': sorted(actual.keys() - expected.keys()),
        'different_values': different,
        'current_english_keys_not_in_archive': sorted(original_en.keys() - actual.keys()),
        'different_from_original_russian': sum(
            key in original_ru and value != original_ru[key] for key, value in actual.items()),
        'added_vs_original_russian': sum(key not in original_ru for key in actual),
        'same_as_current_english': sorted(
            key for key, value in actual.items() if key in original_en and value == original_en[key]),
        'format_review_keys': sorted(key for key, value in actual.items()
                                     if key in original_en and not compatible(original_en[key], value)),
        'latin_only': english_candidates(actual),
    }

def audit_install(archive, folder, home):
    archive, target = target_for(archive)
    folder, home = Path(folder), Path(home)
    manifest, payloads = package_snapshot(folder)
    state, ownership = files_state(target)
    result = {'schema': 1, 'target': str(target), 'package': str(folder.resolve()),
              'ownership_state': state, 'runtime_loading': 'not_verified',
              'note': 'Checks disk data only. Original resources are compared with the build baseline, not all game files.',
              'resources': {}, 'archive_matches': False, 'canonical_archive': None,
              'source_state': 'unknown', 'dictionary_state': 'unknown'}
    # Verify source resources and dictionaries independently of installation.
    raw = {}
    try:
        raw = read_inputs(archive, True, manifest['requested_subtitles'],
                          manifest.get('requested_dota_keys', False))
        hashes = {key: digest(value) for key, value in raw.items()}
        old = manifest['source_sha256']
        changed = sorted(key for key in hashes.keys() | old.keys() if hashes.get(key) != old.get(key))
        result['changed_source_resources'] = changed
        result['source_state'] = 'stale' if changed else 'fresh'
    except (OSError, ValueError, KeyError) as error:
        result['source_error'] = str(error)
    try:
        result['dictionary_state'] = dictionary_status(folder)['state']
    except (OSError, ValueError, KeyError) as error:
        result['dictionary_error'] = str(error)
    expected = {key: payloads[key.rsplit('/',1)[-1]] for key in manifest['resources']}
    if state == 'installed':
        index, chunk = regular(target/INDEX), regular(target/CHUNK)
        result['archive_matches'] = index == payloads[INDEX] and chunk == payloads[CHUNK]
        # Only read owned files; never follow arbitrary foreign archive indexes.
        try:
            actual = read_files(target/INDEX, [EVENT], optional=[SUBTITLES])
            result['canonical_archive'] = encode_package(actual) == (index, chunk)
            for resource in sorted(expected.keys() | actual.keys()):
                original_en, original_ru = {}, {}
                en_name, ru_name = (RESOURCES if resource == EVENT else (SUB_EN, SUB_RU))
                if en_name in raw:
                    _, original_en = parse(raw[en_name], source=en_name)
                if ru_name in raw:
                    _, original_ru = parse(raw[ru_name], source=ru_name)
                expected_entries = parse(expected[resource])[1] if resource in expected else {}
                if resource == EVENT and DOTA_EN in raw and DOTA_RU in raw:
                    _, extra_en = parse(raw[DOTA_EN], source=DOTA_EN, key_filter=EVENT_KEY.match)
                    _, extra_ru = parse(raw[DOTA_RU], source=DOTA_RU, key_filter=EVENT_KEY.match)
                    # Additional event keys are optional; don't count every shared key as missing.
                    original_en = {**{k:v for k,v in extra_en.items() if k in expected_entries}, **original_en}
                    original_ru = {**extra_ru, **original_ru}
                actual_entries = parse(actual[resource])[1] if resource in actual else {}
                comparison = compare_entries(expected_entries, actual_entries, original_en, original_ru)
                comparison['resource_expected'] = resource in expected
                comparison['resource_installed'] = resource in actual
                comparison['bytes_match'] = resource in expected and resource in actual and expected[resource] == actual[resource]
                result['resources'][resource] = comparison
            if files_state(target) != (state, ownership):
                raise ValueError('Installation changed while being checked; retry')
        except (OSError, ValueError, KeyError) as error:
            result['parse_error'] = str(error)
    installed_addon_hash = ownership.get('addon_sha256') if ownership else None
    addon_matches = ADDON_TXT not in payloads and installed_addon_hash is None
    if ADDON_TXT in payloads:
        try:
            addon_state = addon_install.status(archive)
            result['addon_state'] = addon_state['state']
            actual_bytes = regular(addon_install.target_for(archive))
            expected_entries = parse(payloads[ADDON_TXT])[1]
            actual_entries = parse(actual_bytes, source=ADDON_RU)[1]
            original_en = parse(raw[ADDON_EN])[1] if ADDON_EN in raw else {}
            original_ru = parse(raw[ADDON_RU])[1] if ADDON_RU in raw else {}
            comparison = compare_entries(expected_entries, actual_entries, original_en, original_ru)
            comparison.update(resource_expected=True, resource_installed=addon_state['state'] == 'installed',
                              bytes_match=actual_bytes == payloads[ADDON_TXT])
            if addon_install.status(archive) != addon_state:
                raise ValueError('Addon installation changed while being checked; retry')
            result['resources'][ADDON_RU] = comparison
            addon_matches = bool(addon_state['state'] == 'installed' and comparison['bytes_match']
                                 and ownership and ownership.get('addon_sha256') == digest(actual_bytes))
        except (OSError, ValueError, KeyError) as error:
            result['addon_error'] = str(error)
    expected_resources = set(expected) | ({ADDON_RU} if ADDON_TXT in payloads else set())
    result['disk_verified'] = bool(state == 'installed' and result['archive_matches']
                                   and result['canonical_archive'] and not result.get('parse_error')
                                   and addon_matches and set(result['resources']) == expected_resources
                                   and all(item['bytes_match'] for item in result['resources'].values()))
    result['expected_keys'] = sum(len(parse(value)[1]) for value in expected.values())
    if ADDON_TXT in payloads:
        result['expected_keys'] += len(parse(payloads[ADDON_TXT])[1])
    result['matching_keys'] = sum(item['matching_keys'] for item in result['resources'].values())
    result['latin_only_count'] = sum(len(item['latin_only']) for item in result['resources'].values())
    # Reports stay outside the game directory.
    directory = home/'MidwayReports'
    directory.mkdir(exist_ok=True)
    path = directory/('install-audit-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '-' + uuid4().hex[:8] + '.json')
    with path.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    return {key: result[key] for key in ('disk_verified', 'ownership_state', 'archive_matches',
            'source_state', 'dictionary_state', 'expected_keys', 'matching_keys', 'latin_only_count',
            'runtime_loading')} | {'report': str(path)}
