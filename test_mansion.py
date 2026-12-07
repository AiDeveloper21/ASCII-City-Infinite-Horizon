"""Level 008 integration tests, including actual game-loop combat."""
import unittest, math
from game import Game, walkable
from mansion import FLOORS, COUNTS, HP, DAMAGE, STAIR, PORTAL, BOUNDS, Guard, visible
from navigation import GPS, find_route
from missions import journal, MissionNotices
from spy import HOME, AWAY, TRAIN
from agency import AGENCY
import interiors as indoor
from mansion import STRIKES
import test_spy

class EstateTests(unittest.TestCase):
    def ready(self):
        # Construct a completed level-007 checkpoint using the normal restore path.
        g=test_spy.SpyTests().ready();g.spy.stage=9;g.spy.rewarded=True
        return Game(g.snapshot(),seed=44)
    def begin(self):
        g=self.ready();test_spy.SpyTests().talk(g);self.assertEqual(g.mansion.stage,1);return g
    def reach_estate(self,g):
        g.room=None;g.people=[];g.agents=[];g.x,g.y=indoor.ROOMS[FLOORS[0]].approach
        self.assertTrue(g.interact());self.assertEqual(g.room,FLOORS[0]);return g
    def clear_floor(self,g):
        # Approach and alternate punches and kicks via the real game loop.
        room=indoor.ROOMS[g.room]
        for i in range(3000):
            if not g.mansion.guards:break
            if g.room not in FLOORS:self.fail('Unexpected defeat during automated playthrough')
            e=min(g.mansion.guards,key=lambda q:math.dist(q.pos,(g.x,g.y)));d=math.dist(e.pos,(g.x,g.y));vec=(0,0)
            if d>1.08 or not visible(room,(g.x,g.y),e.pos):
                path=find_route(g.room,(g.x,g.y),e.pos);p=path[1] if len(path)>1 and not visible(room,(g.x,g.y),e.pos) else e.pos;vec=(p[0]-g.x,p[1]-g.y)
            keys=set()
            incoming=any(q.windup>0 and math.dist(q.pos,(g.x,g.y))<1.65 for q in g.mansion.guards)
            if incoming:
                vec=(g.x-e.x,g.y-e.y);keys={'u','shift_l'}
            elif d<=1.52 and visible(room,(g.x,g.y),e.pos):
                keys={'y' if d>1.18 or g.mansion.action!='kick' else 't'}
                vec=(0,0)
            g.update(.025,keys,vec)
        self.assertIn(g.room,FLOORS);self.assertFalse(g.mansion.guards,(g.room,g.health));self.assertGreater(g.health,0)
    def test_full_mission(self):
        g=self.ready();tracker=MissionNotices(g);self.assertEqual(journal(g)[7].state,'INCOMPLETE');self.assertEqual(g.target,g.people[0].pos)
        test_spy.SpyTests().talk(g);self.assertEqual(g.mansion.stage,1)
        test_spy.SpyTests().leave(g);self.assertEqual(g.target,indoor.ROOMS[HOME].approach)
        test_spy.SpyTests().enter(g,HOME);test_spy.SpyTests().talk(g);self.assertEqual(g.room,TRAIN);test_spy.SpyTests().arrive(g);self.assertEqual(g.room,AWAY);test_spy.SpyTests().leave(g)
        self.assertEqual(g.target,indoor.ROOMS[FLOORS[0]].approach);self.assertTrue(GPS().update(g));self.reach_estate(g)
        for i,key in enumerate(FLOORS):
            self.assertEqual(g.room,key);self.assertEqual(len(g.mansion.guards),COUNTS[i]);self.assertEqual(g.mansion.stage,i+2)
            g.x,g.y=STAIR if i<2 else PORTAL;self.assertFalse(g.interact());g.x,g.y=indoor.ROOMS[key].spawn
            self.clear_floor(g);self.assertEqual(len(g.mansion.defeated[i]),COUNTS[i])
            g=Game(g.snapshot(),seed=44);self.assertEqual(g.room,key);self.assertFalse(g.mansion.guards)
            g.x,g.y=STAIR if i<2 else PORTAL;self.assertTrue(g.interact())
        self.assertTrue(g.mansion.completed);self.assertEqual(g.snapshot()['unlocked_level'],9);self.assertEqual((g.credits,g.xp),(2000,1760));self.assertEqual(journal(g)[7].state,'COMPLETED')
        self.assertEqual(tracker.poll(g,1).title,'MISSION 008 COMPLETED');self.assertFalse(g.interact())
        g=Game(g.snapshot());self.assertEqual((g.credits,g.xp),(2000,1760));self.assertTrue(g.mansion.completed)
    def test_locked_and_floor_access(self):
        g=Game();g.x,g.y=indoor.ROOMS[FLOORS[0]].approach;self.assertFalse(g.interact());self.assertFalse(g.enter_room(FLOORS[2]));g=self.begin();self.assertFalse(g.enter_room(FLOORS[2]));self.reach_estate(g);self.assertFalse(g.enter_room(FLOORS[1]))
    def test_adaptive_guard(self):
        g=Guard(0,2,8.,8.,HP[2]);first=g.hit(STRIKES["punch"],0);later=g.hit(STRIKES["punch"],0);self.assertLess(later,first);g.hit(STRIKES["kick"],1);self.assertEqual(g.repeats,1)
        self.assertTrue(HP[0]<HP[1]<HP[2]);self.assertTrue(DAMAGE[0]<DAMAGE[1]<DAMAGE[2])
    def test_injury_and_floor_respawn(self):
        g=self.reach_estate(self.begin());e=g.mansion.guards[0];g.x,g.y=e.x,e.y+1.0;g.health=4;e.cooldown=0
        for _ in range(80):
            g.update(.025,set())
            if g.mansion.respawn_grace>0:break
        self.assertEqual(g.room,FLOORS[0]);self.assertEqual(g.health,100);self.assertFalse(g.horror.hospital_requested);self.assertEqual(g.mansion.stage,2)
        self.assertEqual((g.x,g.y),indoor.ROOMS[g.room].spawn);self.assertGreater(g.mansion.respawn_grace,0)
    def test_collision_and_layout(self):
        g=self.reach_estate(self.begin());r=indoor.ROOMS[g.room]
        for i in range(90):
            g.update(.025,{'w','shift_l'});positions=[(g.x,g.y)]+[e.pos for e in g.mansion.guards]
            self.assertTrue(all(indoor.clear(r,*p) for p in positions));self.assertTrue(all(math.dist(a,b)>=.78-1e-8 for i,a in enumerate(positions) for b in positions[i+1:]))
        self.assertTrue(walkable(*indoor.ROOMS[FLOORS[0]].approach));self.assertGreater(BOUNDS[2]-BOUNDS[0],7)
    def test_defeated_guards_persist(self):
        g=self.reach_estate(self.begin());g.horror.arsenal.owned={0,3};g.select_weapon(3);e=g.mansion.guards[0];g.x,g.y=e.x,e.y+1.0
        for _ in range(32):g.update(.05,{'y'})
        self.assertIn(0,g.mansion.defeated[0]);g=Game(g.snapshot());self.assertEqual([e.ident for e in g.mansion.guards],[1]);g.x,g.y=g.room_exit;self.assertTrue(g.interact());self.assertTrue(g.interact());self.assertEqual([e.ident for e in g.mansion.guards],[1])

if __name__=='__main__':unittest.main()
