import itertools, math, unittest
from game import Game, Agent, RADIUS, CARS, PLAZA, walkable, TARGETS

class CollisionTests(unittest.TestCase):
    def assert_separated(self,g):
        positions=[(g.x,g.y)]+[(a.x,a.y) for a in g.agents]
        for p,q in itertools.combinations(positions,2):
            self.assertGreaterEqual(math.dist(p,q),2*RADIUS-1e-8)
    def test_player_cannot_pass_npc_even_sprinting(self):
        g=Game(seed=2);g.x,g.y=10,9;g.agents=[Agent(12,9,'#ffffff',wait=100)]
        for _ in range(20):
            g.update(.35,{'d','shift_l'});self.assert_separated(g)
        self.assertLessEqual(g.x,12-2*RADIUS+1e-8);self.assertFalse(g.moving)
        for _ in range(10):g.update(.025,{'s'});self.assert_separated(g)
        self.assertGreater(g.y,9.5)
    def test_npc_cannot_pass_player(self):
        g=Game(seed=2);g.x,g.y=12,9;g.agents=[Agent(10,9,'#ffffff',path=[(14,9)])]
        for _ in range(160):g.update(.025,set());self.assert_separated(g)
        self.assertNotEqual((g.agents[0].x,g.agents[0].y),(10,9))
    def test_crowd_separation(self):
        for seed in range(6):
            g=Game(seed=seed);g.x,g.y=17,9
            for i in range(1400):
                g.update(.025,({'d'},{'s'},{'a'},{'w'})[(i//100)%4]);self.assert_separated(g)
                for a in g.agents:self.assertTrue(walkable(a.x,a.y))
    def test_car_and_fountain_solid(self):
        for x,y,_ in CARS:self.assertFalse(walkable(x,y))
        self.assertFalse(walkable(*PLAZA))
        g=Game();g.agents=[];g.x,g.y=13,8
        for _ in range(100):g.update(.025,{'w'})
        self.assertGreaterEqual(g.y,6.35+.54+RADIUS-1e-8)
    def test_old_save_relocation(self):
        g=Game();g.x,g.y=CARS[0][:2];g.stage=3
        loaded=Game(g.snapshot());self.assertTrue(walkable(loaded.x,loaded.y));self.assertEqual(loaded.stage,3);self.assert_separated(loaded)
        g.x,g.y=g.agents[0].x,g.agents[0].y;g.stage=5
        loaded=Game(g.snapshot());self.assert_separated(loaded);self.assertEqual((loaded.stage,loaded.credits,loaded.xp),(5,125,110))
