#!/usr/bin/env python3
"""Exercise installation lifecycle in an isolated external test directory."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.sandbox_install import deploy, status

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'update', 'remove', 'status'])
    parser.add_argument('--target', type=Path, default=Path.home()/'MidwayInstallTest',
                        help='External directory named MidwayInstallTest')
    parser.add_argument('--package', type=Path, help='Previously verified build directory')
    parser.add_argument('--dry-run', action='store_true', help='Plan without writing files')
    args = parser.parse_args()
    try:
        if args.action == 'status':
            result = status(args.target, args.package)
        else:
            result = deploy(args.action, args.target, args.package, dry_run=args.dry_run)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f'Test deployment error: {error}\n')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
