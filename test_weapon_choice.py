import unittest
import vtk
from navigation import GPS
from navigation_graphics import RouteVisual
from game import Game
import test_horror
from combat import LOCATIONS,WEAPONS

class WeaponChoiceTests(unittest.TestCase):
    def ready(self):return test_horror.NightfallTests().ready()
    def collect(self,g,key):
        g.enter_room(key);g.x,g.y=g.weapon_pickup
        self.assertTrue(g.interact())
    def test_pickup_does_not_equip(self):
        g=self.ready();g.select_weapon(1);self.collect(g,'ghost_centre')
        self.assertEqual(g.horror.arsenal.owned,{0,1});self.assertEqual(g.horror.arsenal.selected,0)
        self.assertIn(WEAPONS[1].name,g.interaction_message);self.assertIn('Press 2',g.interaction_message)
        self.assertTrue(g.select_weapon(1));self.collect(g,'pharmacy');self.assertEqual(g.horror.arsenal.selected,1)
        self.assertTrue(g.select_weapon(2));self.assertEqual(Game(g.snapshot()).horror.arsenal.selected,2)
    def test_choose_owned_cancels_old_route(self):
        g=self.ready();g.select_weapon(3);self.assertEqual(g.weapon_destination,'electronics')
        self.assertTrue(g.select_weapon(0));self.assertIsNone(g.weapon_destination)
    def test_locked_weapon_never_equips(self):
        g=self.ready();self.collect(g,'ghost_centre');g.select_weapon(1)
        self.assertFalse(g.select_weapon(3));self.assertEqual(g.horror.arsenal.selected,1);self.assertEqual(g.weapon_destination,'electronics')
        self.assertFalse(g.select_weapon(99));self.assertEqual(g.weapon_destination,'electronics')
    def test_arrow_path_is_computed_without_visible_line(self):
        g=self.ready();g.select_weapon(3);gps=GPS();route=gps.update(g);self.assertGreater(len(route),1)
        self.assertIsNotNone(gps.next_point((g.x,g.y)));self.assertGreater(gps.distance,0)
        vis=RouteVisual(vtk.vtkRenderer(),vtk.vtkRenderer());vis.update(route,gps.kind)
        self.assertTrue(all(not a.GetVisibility() for a,_,_ in vis.actors))
        g.toggle_weapon_path();vis.update(route,gps.kind,g.horror.weapon_path_visible)
        self.assertTrue(all(a.GetVisibility() for a,_,_ in vis.actors))
        g.toggle_weapon_path();vis.update(route,gps.kind,g.horror.weapon_path_visible)
        self.assertTrue(all(not a.GetVisibility() for a,_,_ in vis.actors))
        g.health=30;vis.update(gps.update(g),gps.kind,g.horror.weapon_path_visible)
        self.assertTrue(all(a.GetVisibility() for a,_,_ in vis.actors))
    def test_line_preference_persists_and_defaults_off(self):
        g=self.ready();self.assertFalse(g.horror.weapon_path_visible);self.assertTrue(g.toggle_weapon_path())
        self.assertTrue(Game(g.snapshot()).horror.weapon_path_visible)
        g.toggle_weapon_path();self.assertFalse(Game(g.snapshot()).horror.weapon_path_visible)

if __name__=='__main__':unittest.main()
