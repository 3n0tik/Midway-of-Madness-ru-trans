"""Read selected text resources from VPK v1/v2, without modifying archives."""
import struct
import zlib
from pathlib import Path

SIGNATURE = 0x55AA1234
MAX_TREE = 128 * 1024 * 1024
MAX_RESOURCE = 32 * 1024 * 1024

def exact(stream, size):
    data = stream.read(size)
    if len(data) != size:
        raise ValueError('Truncated VPK')
    return data

def read_files(index_path, names, *, optional=()):
    path = Path(index_path)
    if not path.name.endswith('_dir.vpk'):
        raise ValueError('Expected a directory VPK (*_dir.vpk)')
    names = set(names)
    wanted = {name.encode('utf-8'): name for name in names | set(optional)}
    found = {}
    with path.open('rb') as index:
        signature, version, tree_size = struct.unpack('<III', exact(index, 12))
        if signature != SIGNATURE or version not in (1, 2):
            raise ValueError('Unsupported VPK signature/version')
        if tree_size > MAX_TREE:
            raise ValueError('VPK tree exceeds configured size limit')
        data_size = None
        if version == 2:
            data_size, _, _, _ = struct.unpack('<IIII', exact(index, 16))
        tree = exact(index, tree_size)
        data_start = index.tell()
        pos = 0

        def cstring():
            nonlocal pos
            end = tree.find(b'\0', pos)
            if end < 0:
                raise ValueError('Unterminated VPK tree string')
            value = tree[pos:end]
            pos = end + 1
            return value

        while True:
            ext = cstring()
            if not ext:
                break
            while True:
                folder = cstring()
                if not folder:
                    break
                while True:
                    name = cstring()
                    if not name:
                        break
                    if pos + 18 > len(tree):
                        raise ValueError('Truncated VPK entry')
                    crc, preload, archive, offset, length, end = struct.unpack_from(
                        '<IHHIIH', tree, pos)
                    pos += 18
                    if end != 0xffff or pos + preload > len(tree):
                        raise ValueError('Invalid VPK entry')
                    resource = (b'' if folder == b' ' else folder + b'/') + name
                    if ext != b' ':
                        resource += b'.' + ext
                    if resource in wanted:
                        key = wanted[resource]
                        if key in found or preload + length > MAX_RESOURCE:
                            raise ValueError(f'Duplicate or oversized resource: {key}')
                        payload = tree[pos:pos + preload]
                        if length:
                            if archive == 0x7fff:
                                if data_size is not None and offset + length > data_size:
                                    raise ValueError('VPK embedded data exceeds section')
                                index.seek(data_start + offset)
                                payload += exact(index, length)
                            else:
                                chunk = path.with_name(path.name[:-8] + f'_{archive:03d}.vpk')
                                with chunk.open('rb') as stream:
                                    stream.seek(offset)
                                    payload += exact(stream, length)
                        if zlib.crc32(payload) != crc:
                            raise ValueError(f'CRC32 mismatch: {key}')
                        found[key] = payload
                    pos += preload
        if pos != len(tree):
            raise ValueError('Unexpected bytes after VPK tree')
    missing = names - found.keys()
    if missing:
        raise ValueError('Missing VPK resources: ' + ', '.join(sorted(missing)))
    return found
