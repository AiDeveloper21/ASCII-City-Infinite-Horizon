import math,runpy,unittest
from game import Game
from invasion import DIAMOND_ROOM,DIAMOND_POS,SORCERER,HEALER,PROTECTION_RADIUS
from interiors import ROOMS,clear
from missions import MissionNotices,journal
from navigation import GPS

class DiamondTests(unittest.TestCase):
    def ready(self):return Game(runpy.run_path('Test_Mode.pyw')['make_snapshot']('9'),seed=42)
    def acquire(self,g):
        g.enter_room(DIAMOND_ROOM);g.x,g.y=DIAMOND_POS;self.assertTrue(g.interact())
    def test_required_first(self):
        g=self.ready();self.assertEqual(g.target,ROOMS[DIAMOND_ROOM].approach);self.assertEqual(journal(g)[8].total,3)
        for room in (SORCERER,HEALER):
            g.enter_room(room);g.x,g.y=g.people[0].x,g.people[0].y+1;g.interact();self.assertFalse(g.invasion.met)
        self.assertEqual(g.snapshot()['unlocked_level'],9)
    def test_collect_and_route(self):
        g=self.ready();g.enter_room(DIAMOND_ROOM);self.assertEqual(g.target,DIAMOND_POS);self.assertTrue(clear(ROOMS[DIAMOND_ROOM],*DIAMOND_POS));self.assertTrue(GPS().update(g));self.assertFalse(g.invasion.collect(DIAMOND_ROOM,(0,0)))
        notice=MissionNotices(g);g.x,g.y=DIAMOND_POS;self.assertTrue(g.interact());self.assertTrue(g.invasion.diamond);self.assertEqual(notice.poll(g,1).title,'PROTECTION DIAMOND ACQUIRED');self.assertEqual(journal(g)[8].done,1);self.assertEqual(g.target,g.room_exit)
        self.assertFalse(g.invasion.collect(DIAMOND_ROOM,DIAMOND_POS));self.assertEqual((g.credits,g.xp),(2000,1760));self.assertTrue(Game(g.snapshot()).invasion.diamond)
    def test_repels_both_cities_and_cancels_attack(self):
        g=self.ready();self.acquire(g);g.room=None;g.people=[];g.agents=[]
        for x,y in ((101,24.2),(10.9,41.2)):
            g.x,g.y=x,y;e=g.street_creatures[0];e.windup=.01;before=math.dist(e.pos,(x,y));hp=g.health
            for _ in range(40):g.invasion.step(g,.025,set(),())
            self.assertGreater(math.dist(e.pos,(x,y)),before);self.assertEqual(g.health,hp);self.assertEqual(e.windup,0);self.assertEqual(e.state,'REPELLED')
    def test_no_pursuit_at_boundary(self):
        g=self.ready();self.acquire(g);g.room=None;g.people=[];g.agents=[];e=g.invasion.creatures[3];g.x,g.y=101,16.8
        for _ in range(100):g.invasion.step(g,.025,set(),())
        self.assertGreaterEqual(math.dist(e.pos,(g.x,g.y)),PROTECTION_RADIUS);self.assertEqual(g.health,100)
    def test_old_v29_progress(self):
        g=self.ready();d=g.snapshot();d['invasion']={'met':[SORCERER,HEALER],'repelled':[]};g=Game(d);self.assertTrue(g.invasion.diamond);self.assertTrue(g.invasion.completed);self.assertEqual((g.credits,g.xp),(2250,1980))
    def test_old_v29_no_progress(self):
        g=self.ready();d=g.snapshot();d['invasion']={'met':[],'repelled':[]};g=Game(d);self.assertFalse(g.invasion.diamond);self.assertEqual(g.invasion.destination,DIAMOND_ROOM)
