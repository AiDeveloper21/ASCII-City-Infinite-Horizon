import math
import unittest
import interiors as indoor
from district import NIGHTFALL_LAYOUTS
from horror import SITES,WAVE_COUNTS
import test_horror
from game import Game
from navigation import find_route,segment_clear

class ExpandedNightfallTests(unittest.TestCase):
    def ready(self,i):
        g=test_horror.NightfallTests().ready();g.horror.captured=i;g.credits+=250*i;g.xp+=220*i;g.enter_room(SITES[i]);return g

    def test_expanded_layout_and_connected_clear_cells(self):
        for key in SITES:
            r=indoor.ROOMS[key]
            self.assertGreaterEqual(r.width*r.depth,480)
            self.assertEqual(indoor.cell_set(r),indoor.reachable(r),key)
            self.assertTrue(indoor.clear(r,*r.spawn))
            self.assertTrue(indoor.clear(r,*r.exit))
            self.assertTrue(segment_clear(key,(r.width/2,4),(r.width/2,r.depth-2)))
            self.assertFalse(indoor.clear(r,r.width+.1,5))
            self.assertFalse(indoor.clear(r,*r.furniture[0][1:3]))
        self.assertEqual((indoor.ROOMS['cafe'].width,indoor.ROOMS['cafe'].depth),(12,10))

    def test_sprint_and_reposition(self):
        for i,key in enumerate(SITES):
            g=self.ready(i);r=indoor.ROOMS[key]
            # Isolate player movement to measure the real sprint mechanic on the wide aisle.
            g.people=[];g.horror.clear_wave();g.x,g.y=r.width/2,r.depth-3
            start=(g.x,g.y)
            for _ in range(100):g.update(.025,{'w','shift_l'},(0,-1))
            self.assertAlmostEqual(math.dist(start,(g.x,g.y)),11.75,places=5)
            self.assertGreater(g.y,4)
            self.assertTrue(indoor.clear(r,g.x,g.y))

    def test_ghost_groups_and_civilian_routes(self):
        for i,key in enumerate(SITES):
            g=self.ready(i);r=indoor.ROOMS[key]
            self.assertEqual(len(g.horror.enemies),WAVE_COUNTS[i])
            self.assertTrue(all(math.dist(e.pos,r.spawn)>4 for e in g.horror.enemies))
            start=[p.pos for p in g.people]
            for _ in range(60):
                g.update(.025,set())
                self.assertEqual(g.room,key)
                for a in g.people+g.horror.enemies:
                    self.assertTrue(indoor.clear(r,*a.pos,[b.pos for b in g.people+g.horror.enemies if b is not a]+[(g.x,g.y)]))
            self.assertTrue(any(math.dist(p.pos,s)>.5 for p,s in zip(g.people,start)))

    def test_exit_gps_and_save_migration(self):
        for i,key in enumerate(SITES):
            g=self.ready(i);r=indoor.ROOMS[key];g.health=42;g.horror.hospital_requested=True
            g.x,g.y=r.width/2,r.depth-5
            self.assertEqual(g.target,r.exit)
            path=find_route(key,(g.x,g.y),g.target)
            self.assertTrue(path);self.assertEqual(path[-1],r.exit)
            data=g.snapshot();same=Game(data);self.assertEqual((same.x,same.y),(g.x,g.y))
            data.update(version=10,x=6,y=8.2)
            old=Game(data);self.assertEqual((old.x,old.y),r.spawn)
            self.assertEqual((old.health,old.credits,old.xp,old.horror.captured),(g.health,g.credits,g.xp,i))
            self.assertTrue(old.interact());self.assertIsNone(old.room)
            self.assertEqual(old.target,indoor.ROOMS['hospital'].approach)
