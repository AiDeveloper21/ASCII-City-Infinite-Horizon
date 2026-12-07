"""HUD-only regression tests; no render or display needed."""
import unittest
import vtk
from hud import HUD
from game import Game
import test_long_pursuit

class ChaseNoticeTests(unittest.TestCase):
    def setUp(self):
        self.window=vtk.vtkRenderWindow();self.window.SetSize(1280,720)
        self.hud=HUD(self.window)
        self.g=test_long_pursuit.LongPursuitTests().setup_chase()
    def tearDown(self):
        self.window.Finalize()
    def update(self,**kwargs):
        self.hud.update(self.g,self.g.facing,'',kwargs.pop('paused',False),**kwargs)
    def visible(self):
        return all(a.GetVisibility() for a in self.hud.chase_notice_props)
    def test_message_while_driving_and_after_reload(self):
        self.update();self.assertTrue(self.visible())
        self.assertEqual(self.hud.texts['chase_notice_line1'][0].GetInput(),'Escape from the police and')
        self.assertEqual(self.hud.texts['chase_notice_line2'][0].GetInput(),'give the parcel to the scientist.')
        self.assertFalse(any(a.GetVisibility() for a in self.hud.combat_props))
        self.g=Game(self.g.snapshot());self.update();self.assertTrue(self.visible())
    def test_overlays_and_after_chase(self):
        self.update(paused=True);self.assertFalse(self.visible())
        self.update(journal_open=True);self.assertFalse(self.visible())
        self.update(weapon_menu=True);self.assertFalse(self.visible())
        self.update();self.assertTrue(self.visible())
        self.g.spy.pursuit.gate=len(__import__("pursuit").GATES);self.update()
        self.assertEqual(self.hud.texts['chase_notice_line1'][0].GetInput(),'Police pursuit cleared.')
        self.g.spy.pursuit.in_car=False;self.g.spy.stage=6;self.update();self.assertFalse(self.visible())
        self.assertTrue(all(a.GetVisibility() for a in self.hud.combat_props))
    def test_other_levels_hidden(self):
        self.g=Game();self.update();self.assertFalse(self.visible())
