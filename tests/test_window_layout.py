import unittest
from src.window_layout import initial_geometry, layout_mode

class WindowLayoutTests(unittest.TestCase):
    def test_full_hd_work_area(self):
        (w,h,x,y), minimum = initial_geometry((0,0,1920,1040))
        self.assertEqual((w,h), (1200,900))
        self.assertEqual(minimum, (980,600))
        self.assertLessEqual(y+h+32,1040)

    def test_laptop_and_taskbar(self):
        (w,h,x,y), minimum = initial_geometry((0,0,1366,728))
        self.assertLessEqual(h+64,728)
        self.assertEqual(w,1200)
        self.assertLessEqual(minimum[1],h)
        self.assertEqual(layout_mode(w,h),(False,True))

    def test_small_display(self):
        (w,h,x,y), minimum = initial_geometry((40,0,1024,728))
        self.assertLessEqual(x+w,1024)
        self.assertLessEqual(minimum[0],w)
        self.assertEqual(layout_mode(w,h),(True,True))

    def test_layout_modes(self):
        self.assertEqual(layout_mode(1200,900),(False,False))
        self.assertEqual(layout_mode(1000,900),(True,False))
