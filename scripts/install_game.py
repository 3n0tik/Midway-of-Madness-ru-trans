#!/usr/bin/env python3
"""Experimental text-only game installation. Explicit opt-in; no VAC guarantee."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.game_install import deploy_game, game_status
from src.steam_locator import locate_archive

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install','remove','status'])
    parser.add_argument('--dota-path', type=Path)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--apply', action='store_true',
                        help='Confirm Dota is closed and accept unverified compatibility')
    args = parser.parse_args()
    try:
        archive = locate_archive(args.dota_path)
        result = game_status(archive) if args.action == 'status' else deploy_game(
            args.action, archive, args.package, dry_run=not args.apply, confirmed=args.apply)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Game installation error: {error}\n')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
