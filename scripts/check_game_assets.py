"""Verify the owner-approved production asset snapshot before building or deploying."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"ability": 68, "augment": 5, "hero": 29, "item": 72, "relic": 17, "souvenir": 186}
FINGERPRINT = "b0f6bb7822bd9e6ba576a172a9e5efec2d16c9cbb043712c29857ef187ef28ed"

def check(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError(f"Missing asset directory: {root}")
    counts = Counter()
    digest = hashlib.sha256()
    for path in sorted(root.glob("*/*.png"), key=lambda p:p.relative_to(root).as_posix()):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or path.parent.is_symlink() or not re.fullmatch(r"[a-z]+/[a-z0-9_-]+\.png", relative):
            raise ValueError(f"Invalid asset path: {relative}")
        raw = path.read_bytes()
        if len(raw) > 2_000_000 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid PNG: {relative}")
        counts[path.parent.name] += 1
        digest.update((relative + "\t" + hashlib.sha256(raw).hexdigest() + "\n").encode("utf-8"))
    if dict(counts) != EXPECTED:
        raise ValueError(f"Incorrect asset coverage: {dict(counts)}; expected {EXPECTED}")
    if digest.hexdigest() != FINGERPRINT:
        raise ValueError(f"Asset snapshot checksum mismatch: {digest.hexdigest()}")
    print(f"Verified {sum(counts.values())} PNG: {dict(counts)}")
    print(f"SHA256: {digest.hexdigest()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, default=ROOT/"web/game-assets")
    args = parser.parse_args()
    try:
        check(args.assets)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Asset validation failed: {error}\n")
