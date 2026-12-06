"""Read VPK directory metadata for local, read-only resource discovery."""
from pathlib import Path, PurePosixPath
import struct
from .vpk_reader import SIGNATURE, MAX_TREE, exact

def list_resources(index_path):
    path = Path(index_path)
    if not path.name.endswith('_dir.vpk'):
        raise ValueError('Expected directory VPK (*_dir.vpk)')
    with path.open('rb') as stream:
        signature, version, size = struct.unpack('<III', exact(stream, 12))
        if signature != SIGNATURE or version not in (1, 2) or size > MAX_TREE:
            raise ValueError('Unsupported VPK directory')
        if version == 2:
            exact(stream, 16)
        tree = exact(stream, size)
    pos = 0
    def string():
        nonlocal pos
        end = tree.find(b'\0', pos)
        if end < 0:
            raise ValueError('Unterminated VPK string')
        value = tree[pos:end].decode('utf-8')
        pos = end + 1
        return value
    result = {}
    while (ext := string()):
        while (folder := string()):
            while (name := string()):
                if pos + 18 > len(tree):
                    raise ValueError('Truncated VPK entry')
                crc, preload, archive, offset, length, end = struct.unpack_from('<IHHIIH', tree, pos)
                pos += 18
                if end != 0xffff or pos + preload > len(tree):
                    raise ValueError('Invalid VPK entry')
                pos += preload
                resource = ('' if folder == ' ' else folder + '/') + name + ('' if ext == ' ' else '.' + ext)
                p = PurePosixPath(resource)
                if p.is_absolute() or '..' in p.parts or '\\' in resource or ':' in resource or resource in result:
                    raise ValueError('Unsafe or duplicate archive path')
                result[resource] = {'size': preload + length, 'crc32': f'{crc:08x}'}
    if pos != len(tree):
        raise ValueError('Unexpected trailing VPK tree data')
    return result
