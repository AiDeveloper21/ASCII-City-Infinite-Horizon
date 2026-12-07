"""Level 004 mission, ghost AI, collision and save regression tests."""
import unittest, math, tempfile
from pathlib import Path
from game import Game,walkable
from ghosthunt import Hunt,Ghost,CENTRE,SITES,MAX_HP,REWARD,sight
import interiors as indoor
from controls import VK, Keyboard, advance
from storage import Store
from driving import PARK

class HuntTests(unittest.TestCase):
    def ready(self):
        return Game(dict(x=30.5,y=9.5,stage=5,driving=dict(stage=4,gate=5,x=PARK[0],y=PARK[1]),courier=dict(collected=3,delivered=3,completed=True)),seed=12)
    def enter(self,g,key):
        g.x,g.y=indoor.ROOMS[key].approach
        self.assertTrue(g.interact());self.assertEqual(g.room,key)
    def near(self,g,pos,min_r=.82,max_r=1.4):
        room=indoor.ROOMS[g.room];others=[p.pos for p in g.people]+([g.hunt.ghost.pos] if g.hunt.ghost else [])
        options=[(pos[0]+r*math.cos(i*math.pi/16),pos[1]+r*math.sin(i*math.pi/16)) for r in (min_r,(min_r+max_r)/2,max_r) for i in range(32)]
        g.x,g.y=next(p for p in options if indoor.clear(room,*p,others) and sight(room,p,pos) and math.dist(p,indoor.EXIT)>1.35)
    def leave(self,g):
        g.x,g.y=indoor.SPAWN;self.assertTrue(g.interact());self.assertIsNone(g.room)
    def join(self,g):
        self.enter(g,CENTRE);self.near(g,g.people[0].pos);self.assertTrue(g.interact());self.assertTrue(g.hunt.joined);self.leave(g)
    def test_unlock_and_legacy_save(self):
        self.assertFalse(Game().hunt_active);g=self.ready();self.assertTrue(g.hunt_active);self.assertEqual((g.credits,g.xp,g.target),(375,330,indoor.ROOMS[CENTRE].approach));self.assertEqual(g.snapshot()['unlocked_level'],4)
    def test_no_early_hunt(self):
        g=Game();g.enter_room(CENTRE);self.near(g,g.people[0].pos);g.interact();self.assertFalse(g.hunt.joined);self.assertFalse(g.capture_ghost())
    def test_full_three_hunts(self):
        g=self.ready();self.join(g)
        for i,key in enumerate(SITES):
            self.assertEqual(g.target,indoor.ROOMS[key].approach);self.enter(g,key);ghost=g.hunt.ghost;self.assertIsNotNone(ghost);self.assertEqual(ghost.hp,MAX_HP[i]);self.assertFalse(g.capture_ghost())
            self.near(g,ghost.pos)
            # Use the actual held-fire update (AI attacks during combat).
            for j in range(120):
                g.update(.025,{'t'})
                if ghost.weak:break
            self.assertTrue(ghost.weak);self.assertGreater(g.health,0)
            self.near(g,ghost.pos);self.assertTrue(g.capture_ghost());self.assertEqual(g.hunt.captured,i+1);self.assertEqual((g.credits,g.xp),(375+125*(i+1),330+110*(i+1)))
            self.assertFalse(g.capture_ghost());self.assertEqual(g.target,indoor.EXIT);self.leave(g)
        self.enter(g,CENTRE);self.near(g,g.people[0].pos);self.assertTrue(g.interact());self.assertTrue(g.hunt.completed);self.assertEqual(g.snapshot()['unlocked_level'],5);self.assertEqual((g.credits,g.xp),(750,660));g.interact();self.assertEqual((g.credits,g.xp),(750,660));self.assertTrue(Game(g.snapshot()).hunt.completed)
    def test_save_mid_hunt_and_rewards(self):
        g=self.ready();self.join(g);self.enter(g,SITES[0]);ghost=g.hunt.ghost;self.near(g,ghost.pos);ghost.hp=20;self.assertTrue(g.capture_ghost());self.leave(g);self.enter(g,SITES[1]);g.health=67
        with tempfile.TemporaryDirectory() as d:
            s=Store(Path(d)/'p.db');a=s.register('hunter','longpassword');s.save(a[0],g.snapshot());other=Game(s.load(a[0]));s.close()
        self.assertEqual(other.hunt.snapshot(),g.hunt.snapshot());self.assertEqual(other.room,SITES[1]);self.assertEqual(other.hunt.ghost.hp,100);self.assertEqual((other.credits,other.xp,other.health),(500,440,67))
    def test_range_wall_and_cooldown(self):
        h=Hunt();h.joined=True;h.ghost=Ghost(6,1.5,80,80,0)
        # Reception counter is between these points.
        self.assertFalse(sight(indoor.ROOMS['hotel'],(6,3.5),h.ghost.pos));self.assertTrue(h.fire('hotel',(6,3.5)));self.assertEqual(h.ghost.hp,80);self.assertFalse(h.fire('hotel',(6,3.5)))
        h.cooldown=0;h.ghost=Ghost(6,6,80,80,0);self.assertTrue(h.fire('hotel',(6,8)));self.assertEqual(h.ghost.hp,60);self.assertFalse(h.capture('hotel',(6,8)))
        h.ghost.hp=20;self.assertFalse(h.capture('hotel',(6,9)))
    def test_ai_attack_and_recovery(self):
        g=self.ready();self.join(g);self.enter(g,SITES[0]);ghost=g.hunt.ghost;self.near(g,ghost.pos);g.health=1;g.update(.025,set());self.assertEqual(g.health,100);self.assertEqual(g.hunt.captured,0);self.assertEqual((g.x,g.y),indoor.SPAWN);self.assertIsNot(g.hunt.ghost,ghost)
    def test_ai_moves_and_keeps_clear(self):
        g=self.ready();self.join(g);self.enter(g,SITES[0]);ghost=g.hunt.ghost;start=ghost.pos
        for i in range(400):
            g.update(.025,set());self.assertTrue(indoor.clear(indoor.ROOMS[g.room],*ghost.pos));self.assertGreaterEqual(math.dist((g.x,g.y),ghost.pos),.78-1e-8)
            for p in g.people:self.assertGreaterEqual(math.dist(p.pos,ghost.pos),.78-1e-8)
        self.assertGreater(math.dist(start,ghost.pos),.1)
    def test_wrong_building_no_ghost(self):
        g=self.ready();self.join(g);self.enter(g,'cafe');self.assertIsNone(g.hunt.ghost);self.assertFalse(g.capture_ghost());self.assertEqual(g.target,indoor.EXIT)
    def test_key_codes(self):
        self.assertEqual((VK['t'],VK['g']),(0x54,0x47))

if __name__=='__main__':unittest.main()
