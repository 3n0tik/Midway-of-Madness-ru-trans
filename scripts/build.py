#!/usr/bin/env python3
"""Build a text-only event localization in a NEW external directory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.runtime import resource_root
ROOT = resource_root()
from src.keyvalues import parse, render
from src.localization import merge
from src.vpk_reader import read_files
from scripts.validate import load
from src.addon_localization import (read_addon_inputs, build_addon, RU_NAME as ADDON_TXT,
                                    require_complete_sources)

SECTION = 'dark_carnival_game_mode'
NAMES = [SECTION + '_english.txt', SECTION + '_russian.txt']
RESOURCES = ['resource/localization/' + name for name in NAMES]

def safe_output(out, source):
    out = out.resolve()
    source = source.resolve()
    if out.exists():
        raise ValueError('Output directory must not exist')
    if any(part.lower() in ('steamapps', 'dota 2 beta', 'dota_russian') for part in out.parts):
        raise ValueError('Output must be outside the game/Steam directories')
    if source.is_dir() and out.is_relative_to(source):
        raise ValueError('Output must be outside the input directory')
    if source.name.endswith('_dir.vpk'):
        game = source.parent
        if game.name.lower() == 'dota' and game.parent.name.lower() == 'game':
            if out.is_relative_to(game.parent.parent):
                raise ValueError('Output must be outside the game installation')
        if out.is_relative_to(game):
            raise ValueError('Output must be outside the archive directory')
    return out

def merge_event(raw, english, russian):
    """Merge the two current event resources without writing files."""
    en_language, en = parse(raw[NAMES[0]], source=RESOURCES[0])
    ru_language, ru = parse(raw[NAMES[1]], source=RESOURCES[1])
    if en_language.lower() != 'english' or ru_language.lower() != 'russian':
        raise ValueError('Input language mismatch')
    if not en:
        raise ValueError('English input contains no tokens')
    reference = load(english)[SECTION]
    translations = load(russian)[SECTION]
    merged, counts, issues = merge(en, ru, reference, translations)
    payload = render(merged)
    if parse(payload) != ('russian', merged):
        raise ValueError('Output failed round-trip validation')
    report = {
        'section': SECTION,
        'english_keys': len(en),
        'official_russian_keys': len(ru),
        'output_keys': len(merged),
        'counts': counts,
        'issues': issues,
        'obsolete_reference_keys': sorted(reference.keys() - en.keys()),
        'source_sha256': {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
        'output_sha256': hashlib.sha256(payload).hexdigest(),
    }
    return payload, report

def build(source, out, *, vpk=False, english=ROOT/'localization/english.json',
          russian=ROOT/'localization/translations.json'):
    out = safe_output(out, source)
    if vpk:
        entries = read_files(source, RESOURCES)
        raw = {name: entries[resource] for name, resource in zip(NAMES, RESOURCES)}
    else:
        raw = {name: (source/name).read_bytes() for name in NAMES}
    payload, report = merge_event(raw, english, russian)
    addon_raw = read_addon_inputs(source, vpk=vpk)
    require_complete_sources(raw[NAMES[0]], addon_raw)
    addon, addon_report = build_addon(addon_raw, load(english), load(russian))
    if addon is not None:
        report['addon'] = addon_report
    out.mkdir(parents=True, exist_ok=False)
    (out/NAMES[1]).write_bytes(payload)
    if addon is not None:
        (out/ADDON_TXT).write_bytes(addon)
    (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--source-dir', type=Path, help='Directory with extracted EN/RU resources')
    group.add_argument('--vpk', type=Path, help='Read-only path to pak01_dir.vpk')
    parser.add_argument('--out', required=True, type=Path, help='New external output directory')
    parser.add_argument('--english', type=Path, default=ROOT/'localization/english.json')
    parser.add_argument('--russian', type=Path, default=ROOT/'localization/translations.json')
    args = parser.parse_args()
    try:
        report = build(args.vpk or args.source_dir, args.out, vpk=args.vpk is not None,
                       english=args.english, russian=args.russian)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'Build failed: {error}\n')
    print(json.dumps(report['counts'], ensure_ascii=False))
    print(f'Output: {args.out.resolve()}')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
