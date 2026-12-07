import unittest
from mansion import FLOORS, Mansion, Guard, HP, STRIKES

class MeleeTests(unittest.TestCase):
    def setUp(self):
        self.m=Mansion();self.m.stage=2;self.m.spawn(FLOORS[0]);self.e=self.m.guards[0];self.m.guards=[self.e]
        self.e.cooldown=9
    def tick(self,point,keys,frames=1):
        for _ in range(frames):self.m.step(FLOORS[0],.025,point,[],None,keys)
    def test_out_of_range(self):
        self.tick((9,14),{'t'},7);self.assertEqual(self.e.hp,HP[0]);self.assertFalse(self.m.last_hit)
    def test_punch_and_cooldown(self):
        point=(9,9.05);self.tick(point,{'t'},7);self.assertEqual(self.e.hp,HP[0]-STRIKES['punch'].damage);self.assertEqual(self.m.shots,1)
        self.tick(point,{'t'},3);self.assertEqual(self.m.shots,1)
    def test_kick_reach(self):
        point=(9,9.45);self.tick(point,{'y'},10);self.assertEqual(self.e.hp,HP[0]-STRIKES['kick'].damage)
    def test_block_reduces_damage(self):
        def damage(keys):
            m=Mansion();m.stage=2;m.spawn(FLOORS[0]);e=m.guards[0];m.guards=[e];e.windup=.01
            return m.step(FLOORS[0],.025,(9,9.05),[],None,keys)[0]
        self.assertGreater(damage(set()),damage({'u'}));self.assertGreater(damage({'u'}),0)
    def test_guard_misses_outside_melee_range(self):
        self.e.windup=.01;damage,_=self.m.step(FLOORS[0],.025,(9,10),[],None,set());self.assertEqual(damage,0)
    def test_no_automatic_attack(self):
        self.tick((9,9.05),set(),20);self.assertEqual(self.e.hp,HP[0])

if __name__=='__main__':unittest.main()
