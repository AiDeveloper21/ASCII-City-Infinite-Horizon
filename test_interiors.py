import unittest,math,itertools
import interiors as indoor
from mansion import FLOORS
from game import Game,walkable,Agent,TARGETS
from driving import SCHOOL

class InteriorTests(unittest.TestCase):
    def enter(self,key):
        room=indoor.ROOMS[key];g=Game(seed=3);g.agents=[]
        if room.campus:
            g.stage=5;g.x,g.y=SCHOOL;self.assertTrue(g.interact())
            self.assertTrue(g.campus_clear(*room.approach))
        else:self.assertTrue(walkable(*room.approach))
        g.x,g.y=room.approach;self.assertEqual(g.nearby_room(),key);self.assertTrue(g.interact());self.assertEqual(g.room,key);return g
    def test_every_building_entry_and_exit(self):
        for key in (k for k in indoor.ROOMS if k not in ('intercity_train',*FLOORS)):
            with self.subTest(key=key):
                g=self.enter(key);self.assertEqual(len(g.people),3);self.assertEqual(g.target,indoor.ROOMS[key].exit)
                self.assertTrue(g.interact());self.assertIsNone(g.room);self.assertEqual((g.x,g.y),indoor.ROOMS[key].approach)
    def test_people_and_furniture_solid(self):
        for key in (k for k in indoor.ROOMS if k not in ('intercity_train',*FLOORS)):
            g=self.enter(key);room=indoor.ROOMS[key];start=[p.pos for p in g.people]
            for t in range(650):
                g.update(.025,({'w'},{'a'},{'s'},{'d'})[(t//70)%4]);positions=[(g.x,g.y)]+[p.pos for p in g.people]
                for p in positions:self.assertTrue(indoor.clear(room,*p))
                for p,q in itertools.combinations(positions,2):self.assertGreaterEqual(math.dist(p,q),2*indoor.RADIUS-1e-8)
            self.assertTrue(any(p.pos!=v for p,v in zip(g.people,start)))
    def test_talk_to_staff(self):
        for key in (k for k in indoor.ROOMS if k not in ('intercity_train',*FLOORS)):
            g=self.enter(key);p=g.people[0];r=indoor.ROOMS[key]
            options=[(p.x+.95*math.cos(i*math.pi/8),p.y+.95*math.sin(i*math.pi/8)) for i in range(16)]
            g.x,g.y=next(q for q in options if indoor.clear(r,*q,[a.pos for a in g.people]))
            self.assertTrue(g.interact());self.assertIn(':',g.interaction_message);self.assertGreater(g.dialogue_until,g.elapsed)
    def test_save_inside_and_exit(self):
        for key in (k for k in indoor.ROOMS if k not in ('intercity_train',*FLOORS)):
            g=self.enter(key);g=Game(g.snapshot());self.assertEqual(g.room,key);self.assertEqual(g.target,indoor.ROOMS[key].exit);self.assertTrue(g.interact());self.assertIsNone(g.room)
    def test_exit_avoids_crowd(self):
        g=self.enter('cafe');g.agents=[Agent(*indoor.ROOMS['cafe'].approach,'#ffffff')];self.assertTrue(g.interact());self.assertGreaterEqual(math.dist((g.x,g.y),indoor.ROOMS['cafe'].approach),.78-1e-8)
    def test_exploration_does_not_award_mission(self):
        g=self.enter('safehouse');g.update(.1,{'w'});self.assertEqual((g.stage,g.credits,g.xp),(0,0,0))
    def test_apartment_resident_solid(self):
        self.assertFalse(walkable(*indoor.APARTMENT_RESIDENT))
        g=Game();g.x,g.y=5.5,3.05;self.assertTrue(g.interact());self.assertIn('Resident:',g.interaction_message)
