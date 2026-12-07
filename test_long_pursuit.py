"""Regression tests for the V22 extended fictional arcade chase."""
import math
import unittest
import interiors as indoor
from game import Game,walkable
from pursuit import DEPOT,START,POLICE_START,GATES,COURSE_LENGTH,ROUTE_REVISION,Pursuit
from spy import LAB,BUILDINGS,AWAY_AREA,ROADS
from controls import advance
from navigation import find_route,GPS
import test_spy

class LongPursuitTests(unittest.TestCase):
    def setup_chase(self):
        g=test_spy.SpyTests().ready();g.room=None;g.spy.stage=5;g.people=[]
        g.x,g.y=START[0],START[1]-1.8
        self.assertTrue(g.interact());return g

    def test_lab_distance_and_connected_course(self):
        self.assertGreaterEqual(math.dist(indoor.ROOMS[DEPOT].approach,indoor.ROOMS[LAB].approach),70)
        self.assertGreater(COURSE_LENGTH,80)
        self.assertEqual(len(GATES),11)
        self.assertLess(math.dist(GATES[-1],indoor.ROOMS[LAB].approach),3)
        self.assertTrue(all((a,b) in ROADS for a,b in zip((START,)+GATES,GATES)))
        # Verify the footprint, not just pedestrian centre-line clearance.
        for a,b in zip((START,)+GATES,GATES):
            h=math.atan2(b[1]-a[1],b[0]-a[0]);n=math.ceil(math.dist(a,b)*10)
            for i in range(n+1):
                x=a[0]+(b[0]-a[0])*i/n;y=a[1]+(b[1]-a[1])*i/n
                self.assertTrue(all(walkable(x+math.cos(h)*off,y+math.sin(h)*off,.55) for off in (-.52,0,.52)),(x,y))

    def test_long_chase_and_midroute_resume(self):
        g=self.setup_chase();c=g.spy.pursuit;angle=c.car.heading;start=g.elapsed;reloaded=False
        for _ in range(1600):
            if c.cleared:break
            tx,ty=c.target;d=(math.atan2(ty-c.car.y,tx-c.car.x)-c.car.heading+math.pi)%(2*math.pi)-math.pi
            keys={'w'} if abs(d)<.75 or abs(c.speed)<.8 else set()
            if d>.10:keys.add('a')
            elif d<-.10:keys.add('d')
            angle,_=advance(g,angle,.05,keys)
            if c.gate==5 and not reloaded:
                old=c.snapshot();g=Game(g.snapshot());c=g.spy.pursuit;self.assertEqual(c.snapshot(),old);self.assertTrue(g.chase_driving);angle=c.car.heading;reloaded=True
        self.assertTrue(reloaded);self.assertTrue(c.cleared,(c.gate,c.car.pos,c.attempts));self.assertEqual(c.damage,0);self.assertEqual(c.attempts,0)
        self.assertGreater(g.elapsed-start,16);self.assertNotEqual(c.police.pos,POLICE_START)
        for _ in range(25):angle,_=advance(g,angle,.05,{'space'})
        self.assertTrue(g.interact());self.assertEqual(g.spy.stage,6)

    def test_legacy_chase_migrates_without_rewards_loss(self):
        g=self.setup_chase();data=g.snapshot();old=data['spy']['pursuit'];old.pop('route_revision');old.update(car=[95.,21.,0.],police=[91.,18.,0.],gate=3,in_car=True,attempts=2)
        g=Game(data);self.assertEqual(g.spy.stage,5);self.assertTrue(g.chase_driving);self.assertEqual((g.x,g.y),START);self.assertEqual(g.spy.pursuit.gate,0);self.assertEqual(g.spy.pursuit.attempts,2);self.assertEqual((g.credits,g.xp),(1625,1430))
        data=g.snapshot();data['spy']['stage']=9;data['spy']['rewarded']=True;g=Game(data);self.assertTrue(g.spy.completed);self.assertEqual(g.credits,1750)

    def test_gps_new_research_lab(self):
        g=test_spy.SpyTests().ready();g.room=None;g.spy.stage=4;g.x,g.y=indoor.ROOMS[LAB].approach
        route=GPS().update(g);self.assertTrue(route);self.assertEqual(route[-1],indoor.ROOMS[DEPOT].approach)
