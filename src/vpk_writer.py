"""Deterministic unsigned VPK v2 writer for two allowed Russian text resources.

Format reference: https://www.source2.wiki/FileFormats/vpk
The checksums describe our newly generated package, not Valve's archives.
No signing, installation, or modification of existing VPK files.
"""
from collections import defaultdict
import hashlib
import struct
import zlib
from .keyvalues import parse
from .vpk_reader import SIGNATURE, MAX_RESOURCE

EVENT = 'resource/localization/dark_carnival_game_mode_russian.txt'
SUBTITLES = 'resource/subtitles/subtitles_event_dark_carnival_pve_russian.txt'
ALLOWED = frozenset((EVENT, SUBTITLES))
BLOCK = 1024 * 1024

def md5(data):
    # VPK format checksum, not a security or authenticity mechanism.
    return hashlib.md5(data, usedforsecurity=False).digest()

def encode_package(resources):
    """Return (_dir.vpk bytes, _000.vpk bytes) without writing anything."""
    if EVENT not in resources or not resources.keys() <= ALLOWED:
        raise ValueError('Package must contain event localization and only allowed text resources')
    grouped = defaultdict(list)
    chunk = bytearray()
    for path, data in sorted(resources.items()):
        if not isinstance(data, bytes) or not data or len(data) > MAX_RESOURCE:
            raise ValueError(f'Invalid resource bytes: {path}')
        language, entries = parse(data)
        if language.lower() != 'russian' or not entries:
            raise ValueError(f'Expected nonempty Russian localization: {path}')
        folder, name = path.rsplit('/', 1)
        grouped[folder].append((name[:-4], len(chunk), data))
        chunk.extend(data)
    tree = bytearray(b'txt\0')
    for folder, records in sorted(grouped.items()):
        tree.extend(folder.encode('ascii') + b'\0')
        for name, offset, data in records:
            tree.extend(name.encode('ascii') + b'\0')
            tree.extend(struct.pack('<IHHIIH', zlib.crc32(data), 0, 0,
                                    offset, len(data), 0xffff))
        tree.append(0)
    tree.extend(b'\0\0')
    hashes = bytearray()
    for offset in range(0, len(chunk), BLOCK):
        data = chunk[offset:offset+BLOCK]
        hashes.extend(struct.pack('<HHII', 0, 0, offset, len(data)))
        hashes.extend(md5(data))
    # No embedded file data and no signature section (unsigned).
    header = struct.pack('<7I', SIGNATURE, 2, len(tree), 0, len(hashes), 48, 0)
    index = header + tree + hashes + md5(tree) + md5(hashes)
    return bytes(index + md5(index)), bytes(chunk)
