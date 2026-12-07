import math, unittest, tempfile
from pathlib import Path
from game import Game, TARGETS, CREDITS, XP
from driving import SCHOOL, ENTRY, START, GATES, PARK, CONES, car_clear, angle_diff
from storage import Store

class DrivingTests(unittest.TestCase):
    def unlocked(self):
        g=Game(dict(x=30.5,y=9.5,stage=5,elapsed=0),seed=1)
        g.agents=[];return g
    def boarded(self):
        g=self.unlocked();self.assertTrue(g.interact());self.assertTrue(g.interact());return g
    def test_locked_until_level1(self):
        g=Game();g.x,g.y=SCHOOL;self.assertFalse(g.interact());self.assertFalse(g.driving.campus)
    def test_old_save_and_entry(self):
        g=self.unlocked();self.assertEqual((g.credits,g.xp,g.target),(125,110,SCHOOL));self.assertTrue(g.interact());self.assertEqual((g.x,g.y),ENTRY);self.assertTrue(g.interact());self.assertTrue(g.driving.in_car)
    def test_full_course_actual_controls(self):
        g=self.boarded();d=g.driving
        points=[(40,9.5),(44,9.5),(45.8,9.5),(46.8,10.4),(47,11.6),(46.8,12.7),(45.7,13),(43,13),PARK]
        for target in points:
            for i in range(1800):
                dist=math.dist((d.x,d.y),target)
                if dist<(.12 if target==PARK else .38):break
                a=angle_diff(math.atan2(target[1]-d.y,target[0]-d.x),d.heading)
                keys=set()
                if a>.035:keys.add('a')
                elif a<-.035:keys.add('d')
                if d.speed<(.75 if dist<.7 else 1.6):keys.add('w')
                if d.speed>1.75:keys.add('space')
                g.update(.025,keys);self.assertEqual(d.damage,0)
            else:self.fail(f'Cannot reach {target}')
        self.assertEqual(d.stage,3)
        for _ in range(120):g.update(.025,{'space'})
        self.assertEqual(d.stage,4);self.assertEqual((g.credits,g.xp),(250,220));self.assertEqual(g.snapshot()['unlocked_level'],3)
        for _ in range(100):g.update(.025,{'space'})
        self.assertEqual((g.credits,g.xp),(250,220));self.assertTrue(g.interact());self.assertFalse(d.in_car)
        g.x,g.y=ENTRY;self.assertTrue(g.interact());self.assertFalse(d.campus)
    def test_collision_and_retry(self):
        g=self.boarded();d=g.driving
        for _ in range(240):g.update(.025,{'w'})
        self.assertGreater(d.damage,0);self.assertTrue(car_clear(d.x,d.y,d.heading));self.assertTrue(g.retry());self.assertEqual((d.x,d.y,d.damage,d.gate),(*START,0,0))
    def test_parking_damage_and_orientation(self):
        g=self.boarded();d=g.driving;d.stage=3;d.gate=5;d.x,d.y=PARK;d.heading=math.pi;d.damage=10
        for _ in range(100):g.update(.025,{'space'})
        self.assertEqual(d.stage,3);d.damage=0;d.heading=0
        for _ in range(100):g.update(.025,{'space'})
        self.assertEqual(d.stage,3);d.heading=math.pi
        for _ in range(100):g.update(.025,set())
        self.assertEqual(d.stage,3)
    def test_save_reload_during_course(self):
        g=self.boarded();d=g.driving
        for _ in range(80):g.update(.025,{'w'})
        with tempfile.TemporaryDirectory() as td:
            s=Store(Path(td)/'profiles.sqlite3');a=s.register('driver','password123');s.save(a[0],g.snapshot());loaded=Game(s.load(a[0]));s.close()
        self.assertEqual(loaded.driving.snapshot(),d.snapshot());self.assertEqual(loaded.driving.speed,0);self.assertEqual((loaded.credits,loaded.xp),(125,110))
    def test_completed_save_rewards(self):
        g=self.boarded();d=g.driving;d.stage=4;d.gate=5;d.x,d.y=PARK;d.heading=math.pi;g.x,g.y=PARK
        loaded=Game(g.snapshot());self.assertEqual((loaded.credits,loaded.xp),(250,220));self.assertEqual(loaded.driving.stage,4)
    def test_campus_character_collision(self):
        g=self.unlocked();g.interact()
        for _ in range(100):g.update(.025,{'d'})
        self.assertTrue(g.campus_clear(g.x,g.y));self.assertLess(g.x,START[0]-1.08)
