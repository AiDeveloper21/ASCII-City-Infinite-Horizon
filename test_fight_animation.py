import unittest, math
from fight_animation import READY, BLOCK, sample, mix, moving_ready
import test_mansion
from mansion import FLOORS, COUNTS, STRIKES
from game import Game
import interiors as indoor

class FightAnimationTests(unittest.TestCase):
    def test_continuous_keyframes(self):
        for kind in ('punch','kick'):
            self.assertEqual(sample(kind,0),READY);self.assertEqual(sample(kind,1),READY)
            for i in range(1000):
                a,b=sample(kind,i/1000),sample(kind,(i+1)/1000)
                self.assertLess(max(abs(x-y) for x,y in zip(a,b)),2)
    def test_distinct_poses(self):
        punch=sample('punch',.5);kick=sample('kick',.5)
        self.assertGreater(punch[0],70);self.assertLess(punch[1],15)
        self.assertGreater(kick[4],80);self.assertLess(kick[5],0)
        self.assertLess(sample('kick',.25)[5],-90)
        self.assertEqual(mix(READY,BLOCK,1),BLOCK)
    def test_respawn_each_floor_and_persist(self):
        for i,key in enumerate(FLOORS):
            g=test_mansion.EstateTests().reach_estate(test_mansion.EstateTests().begin())
            g.mansion.stage=i+2;g.mansion.defeated=[set(range(COUNTS[j])) if j<i else {0} if j==i else set() for j in range(3)]
            g.enter_room(key);e=g.mansion.guards[0];g.x,g.y=e.x,e.y+1.;g.health=1;e.windup=.01
            old=(g.credits,g.xp);g.horror.hospital_requested=True;g.update(.025,set())
            self.assertEqual(g.room,key);self.assertEqual(g.health,100);self.assertEqual(g.mansion.stage,i+2)
            self.assertEqual((g.x,g.y),indoor.ROOMS[key].spawn);self.assertEqual(g.mansion.defeated[i],{0});self.assertEqual((g.credits,g.xp),old)
            self.assertEqual(len(g.mansion.guards),COUNTS[i]-1);self.assertFalse(g.horror.hospital_requested)
            g.update(.25,{'w','t'});self.assertEqual((g.x,g.y),indoor.ROOMS[key].spawn);self.assertEqual(g.health,100)
            new=Game(g.snapshot());self.assertEqual(new.room,key);self.assertEqual(new.health,100);self.assertEqual(new.mansion.defeated[i],{0})
    def test_no_automatic_hospital_route(self):
        g=test_mansion.EstateTests().reach_estate(test_mansion.EstateTests().begin());g.health=12
        self.assertFalse(g.needs_hospital);self.assertTrue(g.request_hospital());self.assertTrue(g.needs_hospital)

if __name__=='__main__':unittest.main()
