import unittest, math
from game import Game, walkable, pathfind,W,H
from district import ROADS,SPECS
from horror import SITES,WAVE_COUNTS
from ghosthunt import sight
from combat import LOCATIONS
import interiors as indoor
import test_horror

class ExpansionTests(unittest.TestCase):
    def ready(self):return test_horror.NightfallTests().ready()
    def test_connected_road_spine(self):
        # Flood fill on asphalt only, including original boulevard; not merely walking across grass.
        roads=tuple((x,y,w-.45 if w<5 else w,d-.45 if w>5 else d) for x,y,w,d in ROADS)+((16,9.5,32,3),(20,15.8,1.6,8.4),(20,3.5,1.6,7))
        from collections import deque
        points={(x,y) for x in range(W) for y in range(H) if walkable(x+.5,y+.5) and any(abs(x+.5-a)<w/2 and abs(y+.5-b)<d/2 for a,b,w,d in roads)}
        q=deque([(20,9)]);seen={(20,9)}
        while q:
            x,y=q.popleft()
            for n in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if n in points and n not in seen:seen.add(n);q.append(n)
        for n in ((21,30),(21,40),(21,50),(10,50),(21,59)):self.assertIn(n,seen)
    def test_all_new_buildings_reachable(self):
        for key in SPECS:
            p=indoor.ROOMS[key].approach
            self.assertTrue(walkable(*p),key)
            self.assertTrue(pathfind((20,9),(int(p[0]),int(p[1]))),key)
            self.assertEqual(len(indoor.population(indoor.ROOMS[key])),3)
    def test_wave_spawn_and_collisions(self):
        g=self.ready()
        for i,key in enumerate(SITES):
            g.horror.captured=i;g.enter_room(key);self.assertEqual(len(g.horror.enemies),WAVE_COUNTS[i])
            for _ in range(30):
                g.update(.025,set());self.assertEqual(g.room,key)
                for e in g.horror.enemies:
                    self.assertTrue(indoor.clear(indoor.ROOMS[key],*e.pos,[q.pos for q in g.horror.enemies if q is not e]+[p.pos for p in g.people]+[(g.x,g.y)]))
    def test_weapon_navigation_and_hospital_priority(self):
        g=self.ready();self.assertTrue(g.guide_weapon());self.assertEqual(g.weapon_destination,'ghost_centre');self.assertEqual(g.target,indoor.ROOMS['ghost_centre'].approach)
        self.assertFalse(g.select_weapon(3));self.assertEqual(g.target,indoor.ROOMS['electronics'].approach)
        g.enter_room('electronics');self.assertEqual(g.target,g.weapon_pickup);g.x,g.y=g.weapon_pickup;self.assertTrue(g.interact());self.assertIsNone(g.weapon_destination)
        g.x,g.y=indoor.SPAWN;g.interact();g.health=30;self.assertTrue(g.needs_hospital);self.assertEqual(g.target,indoor.ROOMS['hospital'].approach)
    def test_wave_reset_preserves_completed_sites(self):
        g=self.ready();g.horror.captured=1;g.credits+=250;g.xp+=220;g.enter_room('school');self.assertEqual(len(g.horror.enemies),3)
        g.horror.ghost.hp=20;test_horror.NightfallTests().near(g,g.horror.ghost.pos);self.assertTrue(g.capture_ghost());self.assertEqual(g.credits,1000);self.assertEqual(len(g.horror.enemies),2)
        other=Game(g.snapshot());self.assertEqual(other.horror.captured,1);self.assertEqual(other.credits,1000);self.assertEqual(len(other.horror.enemies),3)
