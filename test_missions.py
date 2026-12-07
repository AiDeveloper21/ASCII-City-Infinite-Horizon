import unittest
from game import Game, TARGETS
from missions import journal, detail, MissionNotices
from driving import PARK
from controls import VK

class MissionNotificationTests(unittest.TestCase):
    def ready(self):
        return Game(dict(x=30.5,y=9.5,stage=5,driving=dict(stage=4,gate=5,x=PARK[0],y=PARK[1]),courier=dict(collected=3,delivered=3,completed=True),hunt=dict(joined=True,captured=3,deposited=True)),seed=3)
    def test_new_account(self):
        g=Game();self.assertEqual([r.state for r in journal(g)],['INCOMPLETE']+['LOCKED']*8);self.assertIsNone(MissionNotices(g).poll(g,0))
    def test_checkpoint_and_completion(self):
        g=Game();tracker=MissionNotices(g)
        g.x,g.y=TARGETS[0];g.update(.02,set());self.assertEqual(tracker.poll(g,1).title,'OBJECTIVE COMPLETED')
        for p in TARGETS[1:]:g.x,g.y=p;g.update(.02,set())
        n=tracker.poll(g,2);self.assertEqual(n.title,'MISSION 001 COMPLETED');self.assertIn('+125 CR / +110 XP',n.body)
        self.assertIsNone(tracker.poll(g,8));self.assertEqual((g.credits,g.xp),(125,110))
        self.assertEqual(journal(g)[1].state,'INCOMPLETE')
    def test_saved_state_no_duplicate_notice(self):
        g=self.ready();g.horror.captured=3;g.horror.deposited=True
        g=Game(g.snapshot());self.assertTrue(all(r.state=='COMPLETED' for r in journal(g)[:5]));self.assertEqual(journal(g)[5].state,'INCOMPLETE')
        self.assertIsNone(MissionNotices(g).poll(g,0));self.assertEqual((g.credits,g.xp),(1500,1320))
    def test_nightfall_pending_return(self):
        g=self.ready();g.horror.captured=3
        self.assertEqual(journal(g)[4].state,'INCOMPLETE');self.assertIn('cylinders',journal(g)[4].next)
        tracker=MissionNotices(g);g.horror.deposited=True
        self.assertEqual(tracker.poll(g,1).title,'MISSION 005 COMPLETED');self.assertNotIn('+',tracker.current.body)
    def test_driving_damage_and_retry(self):
        g=Game();g.stage=5;g.driving.stage=2;tracker=MissionNotices(g);g.driving.damage=5
        self.assertEqual(tracker.poll(g,1).title,'DRIVING TEST INCOMPLETE');self.assertIn('retry',detail(g)[1]);g.driving.reset();self.assertNotIn('retry',detail(g)[1])
    def test_partial_hunt_not_complete(self):
        g=self.ready();g.enter_room('cinema');tracker=MissionNotices(g);g.horror.wave_captured=1
        self.assertEqual(tracker.poll(g,1).title,'GHOST CONTAINED');self.assertEqual(journal(g)[4].done,0)
        self.assertIn('remaining',detail(g)[1]);self.assertEqual(VK['n'],0x4e)
    def test_location_rewards_not_paid_again_at_handover(self):
        g=self.ready();tracker=MissionNotices(g);g.horror.captured=1;g.credits+=250;g.xp+=220
        self.assertIn('+250 CR / +220 XP',tracker.poll(g,1).body);self.assertEqual(journal(g)[4].state,'INCOMPLETE')


class JournalKeyboardTests(unittest.TestCase):
    def test_open_close_and_exit(self):
        from test_exit import ExitTests
        result,store,scene=ExitTests().run_game([{'n'},set(),{'escape'},set(),{'f9'}])
        self.assertFalse(result);self.assertFalse(scene.journal_open);self.assertFalse(scene.paused)

if __name__=='__main__':unittest.main()
