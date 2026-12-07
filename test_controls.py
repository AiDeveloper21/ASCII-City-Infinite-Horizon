import math
import unittest
from controls import Keyboard, advance, VK
from game import Game, TARGETS

class ControlsTests(unittest.TestCase):
    def test_held_and_released(self):
        k=Keyboard();k.user32=None;k.down('W');k.down('Shift_L')
        self.assertEqual(k.held(), {'w','shift_l'});k.up('W');self.assertEqual(k.held(),{'shift_l'});k.clear();self.assertFalse(k.held())
    def test_windows_polling_and_focus(self):
        class API:
            focus=17
            held={VK['w'],VK['shift_l']}
            def FindWindowW(self,*args):return 17
            def GetForegroundWindow(self):return self.focus
            def GetAsyncKeyState(self,key):return -32768 if key in self.held else 0
        k=Keyboard();k.user32=API()
        self.assertEqual(k.held(), {'w','shift_l'});k.user32.focus=18;self.assertFalse(k.held())
    def test_camera_relative_movement(self):
        g=Game(seed=1);angle=math.pi/2
        for _ in range(10):angle,_=advance(g,angle,.03,{'w'})
        self.assertGreater(g.y,4.4);self.assertAlmostEqual(g.x,3.5)
        y=g.y;advance(g,angle,.1,set());self.assertEqual(g.y,y)
    def test_wall_with_slow_frames(self):
        g=Game(seed=2)
        for _ in range(20):advance(g,math.pi/2,.35,{'s','shift_l'})
        self.assertGreaterEqual(g.y,1.47-1e-9)
    def test_free_roam_after_completion(self):
        g=Game();g.stage=len(TARGETS);g.credits=125;g.xp=110
        advance(g,math.pi/2,.1,{'w'});self.assertGreater(g.y,3.5);self.assertEqual((g.credits,g.xp),(125,110))

if __name__=='__main__':unittest.main()
