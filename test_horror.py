import unittest,math
from game import Game,walkable,pathfind,W,H
import interiors as indoor
from district import SPECS
from horror import HorrorGhost,SITES,HP,REWARD,HOSPITAL
from ghosthunt import sight,CENTRE
from driving import PARK
class NightfallTests(unittest.TestCase):
    def ready(self):
        return Game(dict(x=30.5,y=9.5,stage=5,driving=dict(stage=4,gate=5,x=PARK[0],y=PARK[1]),courier=dict(collected=3,delivered=3,completed=True),hunt=dict(joined=True,captured=3,deposited=True)),seed=3)
    def near(self,g,pos,r=.95):
        room=indoor.ROOMS[g.room];others=[p.pos for p in g.people]+([e.pos for e in g.horror.enemies] if g.horror_active else [g.active_hunt.ghost.pos] if g.active_hunt.ghost else [])
        g.x,g.y=next(q for rr in (r,1.15,1.35) for i in range(32) for q in [(pos[0]+rr*math.cos(i*math.pi/16),pos[1]+rr*math.sin(i*math.pi/16))] if indoor.clear(room,*q,others) and sight(room,q,pos) and math.dist(q,g.room_exit)>1.35)
    def test_unlock_and_city_paths(self):
        g=self.ready();self.assertTrue(g.horror_active);self.assertEqual((W,H),(32,60));self.assertEqual(g.target,indoor.ROOMS[SITES[0]].approach)
        for key in SPECS:
            p=indoor.ROOMS[key].approach;self.assertTrue(walkable(*p));self.assertTrue(pathfind((30,9),(int(p[0]),int(p[1]))),key)
    def test_fierce_adaptation(self):
        ghost=HorrorGhost(6,6,160,160,0);ghost.react();ghost.react();self.assertGreater(ghost.dodge,0)
        ghost.dodge=0;ghost.update(indoor.ROOMS['school'],.025,(6,7),[],__import__('random').Random(1));self.assertGreater(ghost.windup,0)
    def test_attack_injury_and_hospital(self):
        g=self.ready();g.enter_room('cinema');ghost=g.horror.ghost;self.near(g,ghost.pos);ghost.windup=.01;g.update(.025,set());self.assertLess(g.health,100);self.assertTrue(g.horror.injured);self.assertTrue(g.horror.blood)
        g.request_hospital();self.assertEqual(g.target,g.room_exit);g.x,g.y=indoor.ROOMS[g.room].spawn;g.interact();self.assertEqual(g.target,indoor.ROOMS[HOSPITAL].approach);g.enter_room(HOSPITAL);self.near(g,g.people[0].pos);self.assertTrue(g.interact());self.assertEqual(g.health,100);self.assertFalse(g.horror.injured)
    def test_defeat_needs_doctor(self):
        g=self.ready();g.enter_room('cinema');ghost=g.horror.ghost;self.near(g,ghost.pos);g.health=1;ghost.windup=.01;g.update(.025,set());self.assertEqual(g.room,HOSPITAL);self.assertEqual(g.health,15);self.assertTrue(g.needs_hospital);self.assertIsNone(g.horror.ghost);self.assertEqual(g.horror.captured,0)
    def test_three_hunts_and_reward(self):
        g=self.ready()
        for i,key in enumerate(SITES):
            g.enter_room(key);ghost=g.horror.ghost;self.assertEqual(ghost.hp,HP[i]);self.near(g,ghost.pos)
            self.assertFalse(g.capture_ghost());self.assertTrue(g.horror.fire(key,(g.x,g.y)));self.assertLess(ghost.hp,HP[i]);ghost.hp=20
            self.assertTrue(g.capture_ghost());self.assertEqual(g.credits,750+REWARD[0]*i)
            while g.horror.enemies:
                target=g.horror.ghost;self.near(g,target.pos);target.hp=20;self.assertTrue(g.capture_ghost())
            self.assertFalse(g.capture_ghost());self.assertEqual(g.credits,750+REWARD[0]*(i+1));g.x,g.y=indoor.ROOMS[g.room].spawn;g.interact()
        g.enter_room(CENTRE);self.near(g,g.people[0].pos);self.assertTrue(g.interact());self.assertTrue(g.horror.completed);self.assertEqual(g.snapshot()['unlocked_level'],6);self.assertEqual((g.credits,g.xp),(1500,1320));self.assertEqual(Game(g.snapshot()).credits,1500)
    def test_health_persistence(self):
        g=self.ready();g.health=34;g.horror.injured=True;g.horror.hospital_requested=True;g.x,g.y=16.5,30.5;g.agents=[];other=Game(g.snapshot());self.assertEqual(other.health,34);self.assertTrue(other.needs_hospital);self.assertTrue(other.horror.injured);self.assertGreater(other.y,20)
    def test_combat_actual_held_fire(self):
        g=self.ready();g.enter_room('cinema');ghost=g.horror.ghost;self.near(g,ghost.pos,1.25)
        for _ in range(500):
            if g.room!='cinema' or ghost.weak:break
            # Use actual simulation, back off on telegraphed attack and approach again during recovery.
            dx,dy=g.x-ghost.x,g.y-ghost.y;dist=math.hypot(dx,dy)
            vector=(dx/dist,dy/dist) if ghost.windup and dist<2.3 else (-dx/dist,-dy/dist) if dist>3 else (0,0)
            g.update(.025,{'t'},vector)
        self.assertEqual(g.room,'cinema');self.assertTrue(ghost.weak);self.assertGreater(g.health,0)
if __name__=='__main__':unittest.main()
