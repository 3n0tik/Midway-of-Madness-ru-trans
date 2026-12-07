"""Read explicit event-action IDs from local Dota resources without modifying them.

Unknown layouts fail closed. No IDs are derived from ordering or name hashes.
Only the small numeric/name map is returned; no account or Steam data is read.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.game_recipes import parse_pairs
from src.steam_locator import locate_archive
from src.vpk_reader import read_files

RESOURCE = 'scripts/events/dark_carnival.eventdef'
ACTION_NAME = re.compile(r'dark_carnival_(?:ach_[a-z0-9_]+|hero_unlock_[a-z0-9_]+)\Z')


def action_map(raw):
    nodes = parse_pairs(raw)
    roots = [value for key, value in nodes if key == 'EVENT_ID_DARK_CARNIVAL']
    if len(roots) != 1 or len(nodes) != 1 or not isinstance(roots[0], list):
        raise ValueError('Expected exactly one EVENT_ID_DARK_CARNIVAL definition')
    blocks = [value for key, value in roots[0] if key == 'event_actions']
    if len(blocks) != 1 or not isinstance(blocks[0], list):
        raise ValueError('Expected exactly one event_actions block')
    out = {}
    for name, definition in blocks[0]:
        if not ACTION_NAME.fullmatch(name):
            continue
        if not isinstance(definition, list):
            raise ValueError('Expected a named event action definition')
        ids = [value for key, value in definition if key == 'action_id']
        if len(ids) != 1 or not isinstance(ids[0], str) or not ids[0].isascii() or not ids[0].isdecimal():
            raise ValueError('Expected exactly one explicit action_id')
        number = int(ids[0])
        if not 1 <= number <= 0xffffffff:
            raise ValueError('Event action ID outside uint32 range')
        if name in out:
            raise ValueError('Duplicate event action name')
        out[name] = number
    if not out:
        raise ValueError('No explicit event-action IDs found in this schema; layout needs review')
    if len(set(out.values())) != len(out):
        raise ValueError('A numeric action ID has conflicting names')
    return {'schema': 1, 'eventId': 54, 'source': RESOURCE,
            'sha256': hashlib.sha256(raw).hexdigest(), 'actions': out}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--vpk', type=Path)
    inputs.add_argument('--eventdef', type=Path)
    args = parser.parse_args()
    # Exit 1 = local game unavailable; exit 2 = data read but unrecognized.
    # The companion may use a pinned map only for the former.
    try:
        archive = None if args.eventdef else args.vpk or locate_archive()
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    try:
        raw = args.eventdef.read_bytes() if args.eventdef else read_files(archive, [RESOURCE])[RESOURCE]
    except OSError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
    except (ValueError, KeyError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
    try:
        result = action_map(raw)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
