import unittest, math
import interiors as indoor
from agency import AGENCY, REWARD
from game import Game, walkable
from missions import journal, MissionNotices
from navigation import GPS, segment_clear
import test_horror

class AgencyTests(unittest.TestCase):
    def ready(self):
        g=test_horror.NightfallTests().ready();g.horror.captured=3;g.horror.deposited=True
        return Game(g.snapshot(),seed=3)
    def enter(self,g):
        g.x,g.y=indoor.ROOMS[AGENCY].approach;g.agents=[];self.assertTrue(g.interact());self.assertEqual(g.room,AGENCY)
    def meet(self,g):
        chief=g.people[0];room=indoor.ROOMS[AGENCY]
        g.x,g.y=next(q for i in range(32) for q in [(chief.x+1.05*math.cos(i*math.pi/16),chief.y+1.05*math.sin(i*math.pi/16))] if indoor.clear(room,*q,[p.pos for p in g.people]))
        self.assertTrue(g.interact())
    def test_locked_and_early_visit(self):
        g=Game();self.enter(g);self.meet(g);self.assertFalse(g.agency.visited);self.assertFalse(g.agency.completed);self.assertEqual(g.credits,0);self.assertEqual(journal(g)[5].state,'LOCKED')
    def test_old_save_unlock(self):
        g=self.ready();old=g.snapshot();old.pop('agency');g=Game(old);self.assertTrue(g.agency_active);self.assertEqual(g.target,indoor.ROOMS[AGENCY].approach);self.assertEqual((g.credits,g.xp),(1500,1320));self.assertEqual(journal(g)[5].state,'INCOMPLETE')
    def test_gps_and_hospital_priority(self):
        g=self.ready();gps=GPS();route=gps.update(g);self.assertEqual(gps.kind,'agency');self.assertEqual(route[-1],indoor.ROOMS[AGENCY].approach);self.assertTrue(all(segment_clear(None,a,b) for a,b in zip(route,route[1:])))
        g.health=25;gps.update(g);self.assertEqual(gps.kind,'hospital');g.health=100;self.enter(g);route=gps.update(g);self.assertEqual(route[-1],g.people[0].pos);self.assertTrue(all(segment_clear(AGENCY,a,b) for a,b in zip(route,route[1:])))
        self.meet(g);self.assertTrue(gps.update(g));self.assertEqual(gps.kind,'spy')
    def test_save_mid_mission_and_rewards_once(self):
        g=self.ready();self.enter(g);g=Game(g.snapshot());self.assertTrue(g.agency.visited);self.assertEqual(g.room,AGENCY);self.assertEqual(journal(g)[5].done,1)
        self.meet(g);self.assertTrue(g.agency.completed);self.assertEqual((g.credits,g.xp),(1625,1430));self.assertEqual(g.snapshot()['unlocked_level'],7)
        self.meet(g);g=Game(g.snapshot());self.meet(g);self.assertEqual((g.credits,g.xp),(1625,1430));self.assertTrue(all(r.state=='COMPLETED' for r in journal(g)[:6]))
    def test_appointment_and_completion_notices(self):
        g=test_horror.NightfallTests().ready();g.horror.captured=3;g=Game(g.snapshot());tracker=MissionNotices(g);g.horror.deposited=True
        self.assertEqual(tracker.poll(g,1).title,'MISSION 005 COMPLETED');self.assertEqual(tracker.poll(g,7).title,'AGENCY APPOINTMENT')
        self.enter(g);tracker.poll(g,11);self.meet(g);notice=tracker.poll(g,12);self.assertEqual(notice.title,'MISSION 006 COMPLETED');self.assertIn('+125 CR / +110 XP',notice.body)
    def test_exit_and_staff(self):
        g=self.ready();self.enter(g);self.assertEqual([p.role for p in g.people],['Chief','Intelligence Analyst','Security Officer']);self.assertTrue(g.interact());self.assertIsNone(g.room);self.assertTrue(walkable(g.x,g.y));self.assertFalse(g.agency.completed);self.assertEqual(g.target,indoor.ROOMS[AGENCY].approach)
if __name__=='__main__':unittest.main()
