"""Verify every icon in the primary PE icon group against the generated ICO."""
import argparse
from pathlib import Path
import struct

def expected_images(ico):
    reserved, kind, count = struct.unpack_from('<HHH', ico)
    if reserved or kind != 1 or not count:
        raise ValueError('Invalid ICO header')
    images = {}
    for i in range(count):
        w,h,_,_,planes,bits,length,offset = struct.unpack_from('<BBBBHHII', ico, 6+i*16)
        payload = ico[offset:offset+length]
        if len(payload) != length:
            raise ValueError('Truncated ICO')
        images[(w or 256,h or 256,planes,bits)] = payload
    return images

def verify(exe, ico):
    import pefile  # PyInstaller's Windows build dependency
    pe = pefile.PE(str(exe))
    try:
        groups, icons = {}, {}
        for resource in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if resource.id not in (3, 14):
                continue
            destination = icons if resource.id == 3 else groups
            for entry in resource.directory.entries:
                for language in entry.directory.entries:
                    data = language.data.struct
                    destination[entry.id, language.id] = pe.get_data(data.OffsetToData, data.Size)
        if not groups:
            raise ValueError('No RT_GROUP_ICON in EXE')
        expected = expected_images(Path(ico).read_bytes())
        for (_, lang), group in groups.items():
            reserved, kind, count = struct.unpack_from('<HHH', group)
            if reserved or kind != 1:
                raise ValueError('Invalid icon group')
            actual = {}
            for i in range(count):
                w,h,_,_,planes,bits,length,image_id = struct.unpack_from('<BBBBHHIH', group, 6+i*14)
                payload = icons.get((image_id,lang))
                if payload is None:
                    candidates = [data for (idx,_),data in icons.items() if idx == image_id]
                    if len(candidates) != 1:
                        raise ValueError('Icon image missing or ambiguous')
                    payload = candidates[0]
                if len(payload) != length:
                    raise ValueError('Icon image length mismatch')
                actual[(w or 256,h or 256,planes,bits)] = payload
            if actual != expected:
                raise ValueError('EXE icon group does not match the original jester ICO')
        print(f'PE icon verified: {len(expected)} sizes, {len(groups)} group(s)')
    finally:
        pe.close()

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('exe', type=Path)
    parser.add_argument('ico', type=Path)
    args = parser.parse_args()
    verify(args.exe, args.ico)
