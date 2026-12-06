"""Build the Windows ICO from the exact title-bar logo, with no new dependency."""
import argparse
from pathlib import Path
import struct
import tkinter as tk

ROOT = Path(__file__).resolve().parents[1]
SIZES = (16, 24, 32, 48, 64, 256)

def encode_ico(pixels):
    h, w = len(pixels), len(pixels[0])
    if (w, h) != (32, 25):
        raise ValueError('Expected the original 32x25 title-bar icon')
    entries, images = [], []
    offset = 6 + 16 * len(SIZES)
    for size in SIZES:
        scaled_h = round(size * h / w)
        top = (size - scaled_h) // 2
        xor, mask = bytearray(), bytearray()
        stride = ((size + 31) // 32) * 4
        for y in range(size - 1, -1, -1):
            rowmask = bytearray(stride)
            for x in range(size):
                if top <= y < top + scaled_h:
                    r, g, b = pixels[min(h-1, (y-top)*h//scaled_h)][min(w-1, x*w//size)]
                    xor.extend((b,g,r,255))
                else:
                    xor.extend((0,0,0,0))
                    rowmask[x//8] |= 0x80 >> (x%8)
            mask.extend(rowmask)
        dib = struct.pack('<IiiHHIIiiII', 40, size, size*2, 1, 32, 0,
                          len(xor)+len(mask), 0, 0, 0, 0) + xor + mask
        entries.append(struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0,
                                   1, 32, len(dib), offset))
        images.append(dib)
        offset += len(dib)
    return struct.pack('<HHH',0,1,len(SIZES)) + b''.join(entries) + b''.join(images)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    try:
        logo = tk.PhotoImage(master=root, file=str(ROOT/'MidwayTheme/icon.png'))
        if (logo.width(),logo.height()) != (32,25):
            raise ValueError('Unexpected icon dimensions')
        pixels = [[logo.get(x,y) for x in range(32)] for y in range(25)]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(encode_ico(pixels))
    finally:
        root.destroy()

if __name__ == '__main__':
    main()
