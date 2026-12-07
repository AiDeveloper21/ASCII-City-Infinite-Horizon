import unittest, math, random
from game import Game
import test_horror
from combat import WEAPONS,LOCATIONS,pickup_position,flee
from horror import HorrorGhost,HP
from ghosthunt import sight
import interiors as indoor
class AdvancedCombatTests(unittest.TestCase):
    def ready(self):return test_horror.NightfallTests().ready()
    def test_collect_and_switch_persist(self):
        g=self.ready();self.assertFalse(g.select_weapon(2))
        for key,i in LOCATIONS.items():
            g.enter_room(key);p=g.weapon_pickup;self.assertIsNotNone(p);g.x,g.y=p
            self.assertTrue(g.interact());self.assertIn(i,g.horror.arsenal.owned);self.assertIsNone(g.weapon_pickup)
        self.assertTrue(g.select_weapon(2));other=Game(g.snapshot());self.assertEqual(other.horror.arsenal.owned,{0,1,2,3});self.assertEqual(other.horror.arsenal.selected,2)
    def test_distinct_damage_and_cooldown(self):
        g=self.ready();g.enter_room('cinema');test_horror.NightfallTests().near(g,g.horror.ghost.pos)
        g.horror.arsenal.owned=set(range(4));h=g.horror;ghost=h.ghost
        for i,w in enumerate(WEAPONS):
            g.select_weapon(i);h.cooldown=0;ghost.hp=HP[0];ghost.pressure=ghost.dodge=ghost.windup=ghost.recovery=0
            self.assertTrue(h.fire(g.room,(g.x,g.y)));self.assertEqual(HP[0]-ghost.hp,w.damage);self.assertEqual(h.cooldown,w.interval);self.assertFalse(h.fire(g.room,(g.x,g.y)))
    def test_shockwave_and_recovery(self):
        room=indoor.ROOMS['school'];r=random.Random(8)
        a,b=next((a,b) for a in [(x+.5,y+.5) for x,y in indoor.cells(room)] for b in [(x+.5,y+.5) for x,y in indoor.cells(room)] if 2<math.dist(a,b)<3.1 and sight(room,a,b))
        ghost=HorrorGhost(*a,200,200,0);ghost.attack_count=2
        self.assertEqual(ghost.update(room,.025,b,[],r),0);self.assertEqual(ghost.attack_type,'shockwave');self.assertGreater(ghost.windup,0)
        ghost.windup=.01;self.assertEqual(ghost.update(room,.025,b,[],r),21);self.assertGreater(ghost.recovery,0)
    def test_damage_flash_and_decay(self):
        g=self.ready();g.enter_room('cinema');ghost=g.horror.ghost;test_horror.NightfallTests().near(g,ghost.pos);ghost.windup=.01
        g.update(.025,set());self.assertLess(g.health,100);self.assertGreater(g.horror.damage_flash,0)
        g.horror.ghost=None
        for _ in range(25):g.update(.025,set())
        self.assertEqual(g.horror.damage_flash,0)
    def test_panic_moves_and_collision(self):
        g=self.ready();g.enter_room('cinema');start=[p.pos for p in g.people]
        for _ in range(30):
            g.update(.025,set())
            for p in g.people:
                self.assertTrue(p.panicked)
                self.assertTrue(indoor.clear(indoor.ROOMS[g.room],*p.pos,[q.pos for q in g.people if q is not p]+[(g.x,g.y),g.horror.ghost.pos]))
        self.assertTrue(any(math.dist(p.pos,s)>.3 for p,s in zip(g.people,start)))
    def test_old_save_default_weapon(self):
        g=self.ready();self.assertEqual(g.horror.arsenal.owned,{0});self.assertEqual(g.horror.arsenal.selected,0)
if __name__=='__main__':unittest.main()
