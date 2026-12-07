import math
import runpy
import unittest
from game import Game,walkable
from invasion import SORCERER,HEALER,SPAWNS,REWARD,DIAMOND_ROOM,DIAMOND_POS
from missions import journal,MissionNotices
from navigation import GPS
from interiors import ROOMS
from spy import HOME,AWAY,TRAIN
from mansion import FLOORS

class InvasionTests(unittest.TestCase):
    def ready(self,choice='9'):
        return Game(runpy.run_path('Test_Mode.pyw')['make_snapshot'](choice),seed=11)
    def talk(self,g):
        g.x,g.y=g.people[0].x,g.people[0].y+1
        self.assertTrue(g.interact())
    def leave(self,g):
        g.x,g.y=g.room_exit;self.assertTrue(g.interact())
    def enter(self,g,key):
        g.x,g.y=ROOMS[key].approach;self.assertTrue(g.interact());self.assertEqual(g.room,key)
    def test_locked_visibility_and_staff(self):
        g=Game();self.assertFalse(g.invasion_active);self.assertEqual(g.street_creatures,[]);self.assertEqual(journal(g)[8].state,'LOCKED')
        g.enter_room(HEALER);self.assertEqual(g.people[0].role,'Coordinator')
        g=Game(runpy.run_path('Test_Mode.pyw')['make_snapshot']('8'));g.room=None;g.x,g.y=SPAWNS[3];self.assertFalse(g.street_creatures)
    def test_creatures_in_both_cities(self):
        g=self.ready();self.assertEqual(len(g.street_creatures),3);self.assertTrue(all(e.ident>=3 for e in g.street_creatures))
        self.assertTrue(all(walkable(*p) for p in SPAWNS));g.x,g.y=27,52.15
        self.assertEqual(len(g.street_creatures),3);self.assertTrue(all(e.ident<3 for e in g.street_creatures))
        g.enter_room(HEALER);self.assertFalse(g.street_creatures)
    def test_mission_through_train_and_rewards(self):
        g=self.ready();self.enter(g,DIAMOND_ROOM);g.x,g.y=DIAMOND_POS;self.assertTrue(g.interact());self.leave(g);before=g.credits,g.xp;tracker=MissionNotices(g)
        self.assertEqual(g.target,ROOMS[SORCERER].approach);self.enter(g,SORCERER);self.assertEqual(g.people[0].role,'Sorcerer Supreme');self.talk(g)
        self.assertEqual(g.snapshot()['unlocked_level'],9);self.assertEqual(journal(g)[8].done,2);self.assertEqual((g.credits,g.xp),before)
        g=Game(g.snapshot());self.assertIn(SORCERER,g.invasion.met);self.leave(g);self.assertEqual(g.target,ROOMS[AWAY].approach);self.assertTrue(GPS().update(g))
        self.enter(g,AWAY);self.talk(g);self.assertEqual(g.room,TRAIN)
        for _ in range(40):g.update(.25,set())
        self.assertEqual(g.room,HOME);self.leave(g);self.assertEqual(g.target,ROOMS[HEALER].approach);self.assertTrue(GPS().update(g))
        self.enter(g,HEALER);self.assertEqual(g.people[0].role,'Healer');g.health=56;self.talk(g)
        self.assertEqual(g.health,100);self.assertTrue(g.invasion.completed);self.assertEqual(g.snapshot()['unlocked_level'],10);self.assertEqual(journal(g)[8].state,'COMPLETED');self.assertEqual((g.credits,g.xp),(before[0]+REWARD[0],before[1]+REWARD[1]));self.assertEqual(tracker.poll(g,1).title,'MISSION 009 COMPLETED')
        self.talk(g);g=Game(g.snapshot());self.assertEqual((g.credits,g.xp),(before[0]+REWARD[0],before[1]+REWARD[1]));self.assertTrue(g.invasion.completed)
    def test_attack_and_screen_damage(self):
        g=self.ready();g.agents=[];e=g.street_creatures[0];g.x,g.y=e.x,e.y+1.05
        for _ in range(28):g.update(.025,set())
        self.assertLess(g.health,100);self.assertGreater(g.horror.damage_flash,0)
        self.assertGreaterEqual(math.dist(e.pos,(g.x,g.y)),.78-1e-8)
    def test_repel_optional_and_persist(self):
        g=self.ready();g.agents=[];e=g.street_creatures[0];g.x,g.y=e.x,e.y+2;g.select_weapon(3)
        for _ in range(70):g.update(.025,{'t'})
        self.assertIn(e.ident,g.invasion.repelled);self.assertFalse(g.invasion.completed);self.assertGreater(g.invasion.shots,0)
        self.assertIn(e.ident,Game(g.snapshot()).invasion.repelled)
    def test_hospital_and_healer_preset(self):
        g=self.ready('healer');self.assertEqual(g.invasion.met,{SORCERER});self.assertEqual(g.target,ROOMS[HEALER].approach)
        g=self.ready();g.agents=[];e=g.street_creatures[0];g.x,g.y=e.x,e.y+1.05;g.health=5
        for _ in range(30):g.update(.025,set())
        self.assertEqual(g.room,'hospital');self.assertEqual(g.health,15);self.assertTrue(g.invasion_active)

    def test_v28_save_migration(self):
        d=self.ready().snapshot();d.pop('invasion');d['version']=12;d['level']=8;d['unlocked_level']=9
        g=Game(d);self.assertTrue(g.invasion_active);self.assertFalse(g.invasion.met);self.assertEqual((g.credits,g.xp),(2000,1760));self.assertEqual(g.snapshot()['unlocked_level'],9)
