#!/usr/bin/env python3
"""Offline localization validator. Python 3.9+, no external packages."""
import argparse
import collections
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r'%[A-Za-z_][A-Za-z_0-9]*%{1,3}|\{[sd]:[^{}]+\}|<[^<>]+>|\\n')
SCOPE = re.compile(r'relic_|affix_|augment|souvenir|socket', re.I)

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate key: {key}')
        result[key] = value
    return result

def load(path):
    data = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError(f'{path}: expected an object')
    for section, entries in data.items():
        if not isinstance(entries, dict) or any(not isinstance(v, str) for v in entries.values()):
            raise ValueError(f'{path}: invalid section {section}')
    return data

def tokens(value):
    return collections.Counter(TOKEN.findall(value))

def validate(en, ru, scope=False):
    errors, warnings = [], []
    checked = 0
    for section, entries in en.items():
        if scope and section != 'dark_carnival_game_mode':
            continue
        target = ru.get(section, {})
        for key, source in entries.items():
            if scope and not SCOPE.search(key):
                continue
            checked += 1
            name = f'{section}/{key}'
            if key not in target or not target[key].strip():
                errors.append(f'MISSING {name}')
                continue
            if tokens(source) != tokens(target[key]):
                errors.append(f'TOKENS {name}: missing={dict(tokens(source)-tokens(target[key]))}; extra={dict(tokens(target[key])-tokens(source))}')
            if source == target[key]:
                warnings.append(f'UNCHANGED {name}')
        for key in target.keys() - entries.keys():
            if not scope or SCOPE.search(key):
                warnings.append(f'EXTRA {section}/{key}')
    for section in ru.keys() - en.keys():
        if not scope:
            warnings.append(f'EXTRA SECTION {section}')
    return checked, errors, warnings

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--english', type=Path, default=ROOT/'localization/english.json')
    parser.add_argument('--russian', type=Path, default=ROOT/'localization/translations.json')
    parser.add_argument('--scope', choices=['all','event-items'], default='all')
    args = parser.parse_args()
    checked, errors, warnings = validate(load(args.english), load(args.russian), args.scope == 'event-items')
    for line in errors + warnings:
        print(line)
    print(f'Checked: {checked}; errors: {len(errors)}; warnings: {len(warnings)}')
    return bool(errors)

if __name__ == '__main__':
    raise SystemExit(main())
