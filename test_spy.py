import unittest, math
from game import Game, walkable, pathfind
from spy import HOME, AWAY, LAB, TRAIN, CONSOLE, CORE, BUILDINGS, ROADS
from agency import AGENCY
from pursuit import DEPOT,PARCEL,START,GATES
from controls import advance
import test_agency
from navigation import GPS,segment_clear
from missions import MissionNotices,journal
import interiors as indoor

class SpyTests(unittest.TestCase):
    def ready(self):
        helper=test_agency.AgencyTests();g=helper.ready();helper.enter(g);helper.meet(g);return g
    def talk(self,g):
        p=g.people[0];r=indoor.ROOMS[g.room]
        g.x,g.y=next(q for i in range(32) for q in [(p.x+1.04*math.cos(i*math.pi/16),p.y+1.04*math.sin(i*math.pi/16))] if indoor.clear(r,*q,[a.pos for a in g.people]) and math.dist(q,indoor.EXIT)>1.35)
        self.assertTrue(g.interact())
    def enter(self,g,key):
        g.x,g.y=indoor.ROOMS[key].approach;self.assertTrue(g.interact());self.assertEqual(g.room,key)
    def leave(self,g):
        g.x,g.y=indoor.SPAWN;self.assertTrue(g.interact());self.assertIsNone(g.room)
    def arrive(self,g):
        for i in range(100):
            g.update(.25,set())
            if g.room!=TRAIN:break
        self.assertNotEqual(g.room,TRAIN)
    def drive_course(self,g):
        # Exercise the same keyboard-driven movement that the UI uses.
        c=g.spy.pursuit;angle=c.car.heading
        for _ in range(1600):
            if c.cleared:break
            tx,ty=c.target;d=(math.atan2(ty-c.car.y,tx-c.car.x)-c.car.heading+math.pi)%(2*math.pi)-math.pi
            keys={'w'} if abs(d)<.75 or abs(c.speed)<.8 else set()
            if d>.10:keys.add('a')
            elif d<-.10:keys.add('d')
            angle,_=advance(g,angle,.05,keys)
        self.assertTrue(c.cleared,(c.gate,c.car.pos,c.attempts));self.assertEqual(c.damage,0)
        for _ in range(20):angle,_=advance(g,angle,.05,{'space'})
    def test_complete_campaign(self):
        g=self.ready();tracker=MissionNotices(g);self.assertEqual(journal(g)[6].state,'INCOMPLETE');self.talk(g);self.assertEqual(g.spy.stage,1)
        self.leave(g);self.enter(g,HOME);self.talk(g);self.assertEqual(g.room,TRAIN);self.assertFalse(g.interact())
        self.arrive(g);self.assertEqual((g.room,g.spy.stage),(AWAY,2));self.leave(g);self.enter(g,LAB);self.talk(g)
        self.assertEqual(g.spy.stage,3);g.x,g.y=CORE;g.interact();self.assertEqual(g.spy.stage,3)
        g.x,g.y=CONSOLE;self.assertTrue(g.interact());self.assertEqual(g.spy.stage,4)
        g.x,g.y=CORE;self.assertFalse(g.interact());self.assertEqual(g.spy.stage,4)
        self.leave(g);self.enter(g,DEPOT);g.x,g.y=PARCEL;self.assertTrue(g.interact());self.assertEqual(g.spy.stage,5)
        self.leave(g);g.x,g.y=START[0],START[1]-1.8;self.assertTrue(g.interact());self.assertTrue(g.chase_driving)
        self.drive_course(g);self.assertTrue(g.interact());self.assertEqual(g.spy.stage,6)
        self.enter(g,LAB);self.talk(g);self.assertEqual(g.spy.stage,7)
        g.x,g.y=CORE;self.assertTrue(g.interact());self.assertIn('spectral portal',g.interaction_message);self.assertEqual(g.spy.stage,8)
        self.leave(g);self.enter(g,AWAY);self.talk(g);self.arrive(g);self.assertEqual(g.room,HOME)
        self.leave(g);self.enter(g,AGENCY);self.talk(g);self.assertTrue(g.spy.completed);self.assertEqual((g.credits,g.xp),(1750,1540));self.assertEqual(g.snapshot()['unlocked_level'],8)
        self.assertEqual(tracker.poll(g,1).title,'MISSION 007 COMPLETED');self.talk(g);self.assertEqual(Game(g.snapshot()).credits,1750)
        self.assertTrue(g.retry());self.assertEqual(g.spy.stage,1);self.assertEqual(Game(g.snapshot()).credits,1750)
        g.spy.stage=8;self.talk(g);self.assertTrue(g.spy.completed);self.assertEqual(g.credits,1750)
    def test_save_train_and_region(self):
        g=self.ready();self.talk(g);self.leave(g);self.enter(g,HOME);self.talk(g);g.update(.3,set());g=Game(g.snapshot());self.assertEqual(g.room,TRAIN);self.assertLess(g.spy.remaining,8);self.arrive(g);self.leave(g);g=Game(g.snapshot());self.assertTrue(g.in_ridgeview);self.assertEqual(g.spy.stage,2)
        self.enter(g,LAB);self.talk(g);g.x,g.y=CONSOLE;g.interact();g=Game(g.snapshot());self.assertEqual(g.spy.stage,4);self.assertEqual(g.target,indoor.EXIT)
    def test_gps_and_rail_isolation(self):
        g=self.ready();self.talk(g);self.leave(g);gps=GPS();route=gps.update(g);self.assertEqual(route[-1],indoor.ROOMS[HOME].approach);self.assertTrue(all(segment_clear(None,a,b) for a,b in zip(route,route[1:])))
        self.assertFalse(walkable(55,25));self.assertFalse(pathfind((20,9),(78,24)));self.enter(g,HOME);self.talk(g);self.arrive(g);self.leave(g);route=gps.update(g);self.assertEqual(route[-1],indoor.ROOMS[LAB].approach);self.assertTrue(all(segment_clear(None,a,b) for a,b in zip(route,route[1:])))
        g.health=25;gps.update(g);self.assertEqual(gps.kind,'hospital');self.assertEqual(g.target,indoor.ROOMS[AWAY].approach)
    def test_road_and_building_access(self):
        # Every junction is part of one graph, and each road centreline is clear of solids.
        nodes={p for road in ROADS for p in road};seen={ROADS[0][0]}
        for _ in nodes:
            for a,b in ROADS:
                if a in seen or b in seen:seen.update((a,b))
        self.assertEqual(seen,nodes)
        for a,b in ROADS:self.assertTrue(segment_clear(None,a,b),(a,b))
        for key in BUILDINGS:
            p=indoor.ROOMS[key].approach;self.assertTrue(walkable(*p),key);self.assertTrue(pathfind((78,24),(int(p[0]),int(p[1]))),key)
    def test_pursuit_saved_retry_and_legacy(self):
        g=self.ready();g.spy.stage=5;g.room=None;g.x,g.y=START[0],START[1]-1.8;g.people=[]
        self.assertTrue(g.interact());g.update(.25,{'w'});c=g.spy.pursuit
        self.assertNotEqual(c.police.pos,__import__('pursuit').POLICE_START);self.assertGreater(c.speed,0)
        g=Game(g.snapshot());self.assertTrue(g.chase_driving);self.assertEqual(g.spy.pursuit.car.pos,c.car.pos)
        self.assertTrue(g.retry());self.assertEqual(g.spy.pursuit.car.pos,START)
        self.assertEqual(g.spy.pursuit.attempts,1);self.assertFalse(g.interact())
        old=g.snapshot();old['spy']={'stage':5};self.assertEqual(Game(old).spy.stage,8)
        old['spy']={'stage':6};g=Game(old);self.assertTrue(g.spy.completed);self.assertEqual(g.credits,1750)
    def test_pursuit_capture_resets(self):
        g=self.ready();g.spy.stage=5;g.room=None;g.x,g.y=START[0],START[1]-1.8;g.people=[];g.agents=[];g.interact()
        for _ in range(40):g.update(.2,set())
        self.assertGreater(g.spy.pursuit.attempts,0);self.assertEqual(g.spy.stage,5);self.assertEqual(g.credits,1625)
    def test_locked_train(self):
        g=Game();g.agents=[];self.enter(g,HOME);self.talk(g);self.assertEqual(g.room,HOME);self.assertEqual(g.spy.stage,0);self.assertFalse(g.spy_active)
