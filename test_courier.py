"""Level 003 integration and traffic regression checks."""
import math
import unittest
import tempfile
from pathlib import Path
from game import Game, RADIUS, WALLS
from courier import Courier, DISPATCH, SHOPS, schedule, TrafficCar
from storage import Store
from driving import PARK, ENTRY
import interiors as indoor


class CourierTests(unittest.TestCase):
    def ready(self):
        g=Game(dict(x=30.5,y=9.5,stage=5,elapsed=0,driving=dict(stage=4,gate=5,x=PARK[0],y=PARK[1],heading=math.pi)),seed=3)
        self.assertTrue(g.courier_active)
        return g

    def enter(self,g,key):
        # Place at the entrance to isolate the interaction; walking indoors
        # is exercised by the existing V9 suite and by test_walk_to_staff.
        g.x,g.y=indoor.ROOMS[key].approach
        self.assertTrue(g.interact());self.assertEqual(g.room,key)

    def near_staff(self,g):
        staff=g.people[0];room=indoor.ROOMS[g.room]
        choices=[(staff.x+math.cos(i*math.pi/8),staff.y+math.sin(i*math.pi/8)) for i in range(16)]
        g.x,g.y=next(p for p in choices if indoor.clear(room,*p,[q.pos for q in g.people]))

    def leave(self,g):
        g.x,g.y=indoor.SPAWN;self.assertTrue(g.interact());self.assertIsNone(g.room)

    def test_unlock_and_old_save(self):
        g=Game();self.assertFalse(g.courier_active)
        g=self.ready();self.assertEqual((g.credits,g.xp,g.target),(250,220,indoor.ROOMS[DISPATCH].approach))
        self.assertEqual(g.snapshot()['unlocked_level'],3)
        self.assertEqual(g.courier.route,schedule())
        self.assertEqual(set(g.courier.route),set(SHOPS))

    def test_full_delivery_and_reward_once(self):
        g=self.ready();self.enter(g,DISPATCH);self.near_staff(g)
        for n in range(1,4):
            self.assertTrue(g.interact());self.assertEqual(g.courier.inventory,n)
        g.interact();self.assertEqual(g.courier.inventory,3)
        self.leave(g)
        for n,key in enumerate(g.courier.route,1):
            self.enter(g,key);self.near_staff(g);self.assertTrue(g.interact())
            self.assertEqual((g.courier.delivered,g.courier.inventory),(n,3-n))
            g.interact();self.assertEqual(g.courier.delivered,n);self.leave(g)
        self.assertEqual((g.credits,g.xp),(250,220))
        self.enter(g,DISPATCH);self.near_staff(g);self.assertTrue(g.interact())
        self.assertTrue(g.courier.completed);self.assertEqual((g.credits,g.xp),(375,330))
        g.interact();self.assertEqual((g.credits,g.xp),(375,330))
        self.assertEqual(g.snapshot()['unlocked_level'],4)
        restored=Game(g.snapshot());self.assertTrue(restored.courier.completed);self.assertEqual((restored.credits,restored.xp),(375,330))

    def test_wrong_shop_and_visitor(self):
        c=Courier();self.assertIsNone(c.interact(DISPATCH,False))
        for _ in range(3):c.interact(DISPATCH,True)
        other=next(k for k in SHOPS if k!=c.destination)
        self.assertIsNone(c.interact(other,True));self.assertIsNone(c.interact(c.destination,False));self.assertEqual(c.inventory,3)
        self.assertIsNone(c.interact(DISPATCH,True))

    def test_save_resume_mid_delivery(self):
        g=self.ready();self.enter(g,DISPATCH);self.near_staff(g)
        for _ in range(3):g.interact()
        self.leave(g);self.enter(g,g.courier.destination);self.near_staff(g);g.interact()
        with tempfile.TemporaryDirectory() as td:
            s=Store(Path(td)/'test.db');a=s.register('courier','password123');s.save(a[0],g.snapshot());loaded=Game(s.load(a[0]));s.close()
        self.assertEqual(loaded.courier.snapshot(),g.courier.snapshot());self.assertEqual(loaded.room,g.room);self.assertEqual(loaded.target,indoor.EXIT)
        self.assertEqual((loaded.credits,loaded.xp),(250,220))

    def test_walk_to_staff(self):
        for key in (DISPATCH,)+SHOPS:
            g=self.ready();self.enter(g,key);g.people=g.people[:1];p=g.people[0];room=indoor.ROOMS[key]
            choices=[(x,y) for x,y in indoor.cells(room) if .8<math.dist((x+.5,y+.5),p.pos)<1.4]
            paths=[indoor.path(room,(int(g.x),int(g.y)),t,{(int(p.x),int(p.y))}) for t in choices]
            path=min((v for v in paths if v),key=len)
            for x,y in path:
                for _ in range(300):
                    dx,dy=x-g.x,y-g.y
                    if math.hypot(dx,dy)<.075:break
                    g.update(.02,set(),(dx,dy))
                else:self.fail('blocked indoor staff route '+key)
            self.assertIs(g.nearby_person(),p)

    def test_traffic_yields_and_resumes(self):
        c=TrafficCar(10,8.75,1,'#ffffff');c.step(0,[],RADIUS)
        for _ in range(200):c.step(.025,[(13,8.75)],RADIUS);self.assertFalse(c.hits(13,8.75,RADIUS))
        self.assertTrue(c.waiting);old=c.x
        for _ in range(40):c.step(.025,[],RADIUS)
        self.assertGreater(c.x,old)

    def test_traffic_clearance_and_crowd(self):
        g=self.ready()
        for i in range(2000):
            keys=({'w'},{'a'},{'s'},{'d'},set())[(i//100)%5];g.update(.025,keys)
            for car in g.traffic:
                if not car.active:continue
                for p in [(g.x,g.y)]+[(a.x,a.y) for a in g.agents]:self.assertFalse(car.hits(*p,RADIUS))
                for a,b,c,d in WALLS:
                    self.assertFalse(car.x+1.08>a and car.x-1.08<c and car.y+.53>b and car.y-.53<d)
        self.assertTrue(all(c.active for c in g.traffic))

    def test_reenter_school_and_resume(self):
        g=self.ready();g.update(.1,set());self.assertTrue(any(c.active for c in g.traffic))
        g.x,g.y=30.5,9.5;self.assertTrue(g.interact());self.assertFalse(any(c.active for c in g.traffic));self.assertFalse(g.courier_active)
        g.x,g.y=ENTRY;self.assertTrue(g.interact());self.assertTrue(g.courier_active)

if __name__=='__main__':unittest.main()
