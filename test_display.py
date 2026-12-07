import unittest
from display_settings import fit_window
class DisplayTests(unittest.TestCase):
    def test_native_4k(self):self.assertEqual(fit_window((3840,2160),(3840,2160),True),(3840,2160))
    def test_small_screen(self):
        w,h=fit_window((3840,2160),(1920,1080));self.assertLessEqual(w,1888);self.assertLessEqual(h,988);self.assertAlmostEqual(w/h,16/9,places=2)
    def test_hd(self):self.assertEqual(fit_window((1280,720),(1920,1080)),(1280,720))
