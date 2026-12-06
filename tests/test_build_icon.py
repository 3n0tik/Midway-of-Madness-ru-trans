import struct
import unittest
from scripts.build_icon import encode_ico, SIZES

class BuildIconTests(unittest.TestCase):
    def test_multi_resolution_icon_preserves_pixels(self):
        pixels = [[(200,40,20)]*32 for _ in range(25)]
        ico = encode_ico(pixels)
        self.assertEqual(struct.unpack_from('<HHH',ico),(0,1,len(SIZES)))
        for i,size in enumerate(SIZES):
            w,h,_,_,planes,bits,length,offset = struct.unpack_from('<BBBBHHII',ico,6+i*16)
            self.assertEqual((w or 256,h or 256,planes,bits),(size,size,1,32))
            self.assertEqual(struct.unpack_from('<Iii',ico,offset),(40,size,size*2))
            self.assertLessEqual(offset+length,len(ico))
            center = offset+40+4*((size//2)*size+size//2)
            self.assertEqual(ico[center:center+4],bytes((20,40,200,255)))
