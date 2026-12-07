import unittest,math
from navigation import GPS,find_route,segment_clear,menu_choice,MENU_ROWS
from combat import LOCATIONS,pickup_position
import interiors as indoor
from game import Game,SPAWN
import test_horror

class NavigationTests(unittest.TestCase):
    def ready(self):return test_horror.NightfallTests().ready()
    def assertRoute(self,room,start,goal):
        r=find_route(room,start,goal);self.assertGreaterEqual(len(r),2,(room,start,goal));self.assertEqual(r[0],start);self.assertEqual(r[-1],goal)
        self.assertTrue(all(segment_clear(room,a,b) for a,b in zip(r,r[1:])))
        return r
    def test_all_supplies_from_apartment_and_south(self):
        for key in LOCATIONS:
            for start in (SPAWN,(21.3,50),(30.5,9.5)):
                self.assertRoute(None,start,indoor.ROOMS[key].approach)
    def test_indoor_supply_paths(self):
        for key in LOCATIONS:self.assertRoute(key,indoor.SPAWN,pickup_position(key))
    def test_route_avoids_building(self):
        a,b=(15.,7.5),(15.,17.5);r=self.assertRoute(None,a,b);self.assertFalse(segment_clear(None,a,b));self.assertGreater(len(r),2)
    def test_selection_and_transition(self):
        g=self.ready();gps=GPS();g.select_weapon(3);self.assertEqual(g.weapon_destination,'electronics');self.assertTrue(gps.update(g));self.assertEqual(gps.kind,'weapon')
        g.enter_room('cafe');self.assertEqual(gps.update(g)[-1],indoor.EXIT);self.assertTrue(gps.instruction(g,0).startswith('ARRIVED'))
        g.leave_room();self.assertEqual(gps.update(g)[-1],indoor.ROOMS['electronics'].approach)
        g.enter_room('electronics');self.assertEqual(gps.update(g)[-1],g.weapon_pickup);g.x,g.y=g.weapon_pickup;self.assertIn('collect',gps.instruction(g,0));self.assertTrue(g.interact());self.assertFalse(gps.update(g));self.assertIsNone(g.weapon_destination)
    def test_hospital_priority_resume(self):
        g=self.ready();g.select_weapon(2);gps=GPS();g.health=30;self.assertEqual(gps.update(g)[-1],indoor.ROOMS['hospital'].approach);self.assertEqual(gps.kind,'hospital');g.health=100;self.assertEqual(gps.update(g)[-1],indoor.ROOMS['pharmacy'].approach);self.assertEqual(gps.kind,'weapon')
    def test_combat_queues_route(self):
        g=self.ready();g.select_weapon(2);g.enter_room('cinema');gps=GPS();self.assertFalse(gps.update(g));self.assertEqual(g.weapon_destination,'pharmacy');g.leave_room();self.assertTrue(gps.update(g))
    def test_route_saved_and_reroutes(self):
        g=self.ready();g.select_weapon(2);g=Game(g.snapshot());gps=GPS();r=gps.update(g);self.assertTrue(r);g.x,g.y=21.3,50.;r2=gps.update(g);self.assertNotEqual(r,r2);self.assertEqual(r2[0],(21.3,50.))
    def test_menu_click_regions(self):
        for i,y in enumerate(MENU_ROWS):self.assertEqual(menu_choice(.5,y),i)
        self.assertEqual(menu_choice(.5,.18),-1);self.assertIsNone(menu_choice(.1,.65));self.assertIsNone(menu_choice(.5,.99))
if __name__=='__main__':unittest.main()
