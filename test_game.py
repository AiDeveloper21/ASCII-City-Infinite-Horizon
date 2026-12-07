import math
import tempfile
import unittest
from pathlib import Path
from game import Game, TARGETS, walkable, pathfind
from storage import Store

class GameTests(unittest.TestCase):
    def test_mission_route_and_rewards(self):
        g=Game(seed=42)
        # Drive the character along BFS cell centers with real movement updates.
        def go(x,y):
            for _ in range(300):
                dx,dy=x-g.x,y-g.y
                if g.completed or math.hypot(dx,dy)<.09:return
                keys=set()
                if abs(dx)>.04:keys.add('d' if dx>0 else 'a')
                if abs(dy)>.04:keys.add('s' if dy>0 else 'w')
                g.update(.02,keys)
            self.fail(f'Cannot reach {x,y}: at {g.x,g.y}')
        for i,(x,y) in enumerate(TARGETS):
            path=pathfind((int(g.x),int(g.y)),(int(x),int(y)))
            for px,py in path:
                if g.stage>i:break
                go(px,py)
            if g.stage==i:go(x,y)
            self.assertEqual(g.stage,i+1)
        self.assertTrue(g.completed);self.assertEqual((g.credits,g.xp),(125,110))
        g.update(.05,{'d'});self.assertEqual(g.credits,125)
        saved=Game(g.snapshot());self.assertTrue(saved.completed);self.assertEqual(saved.xp,110)
    def test_wall_and_order(self):
        g=Game(seed=1)
        for _ in range(200):g.update(.025,{'w'})
        self.assertGreaterEqual(g.y,1.47-1e-9)
        g.x,g.y=TARGETS[-1];g.update(.02,set());self.assertEqual(g.stage,0)
        self.assertFalse(walkable(12.5,2.5))
    def test_agents_move(self):
        g=Game(seed=5);starts=[(a.x,a.y) for a in g.agents]
        for _ in range(700):
            g.update(.025,set())
            for a in g.agents:self.assertTrue(walkable(a.x,a.y))
        self.assertTrue(all((a.x,a.y)!=start for a,start in zip(g.agents,starts)))
    def test_accounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'db.sqlite';s=Store(p)
            a=s.register('PlayerOne','TestPass123');b=s.register('PlayerTwo','TestPass234')
            self.assertEqual(s.login('playerone','TestPass123'),a)
            with self.assertRaises(ValueError):s.login('PlayerOne','wrongpass')
            with self.assertRaises(ValueError):s.register('PLAYERONE','Different123')
            with self.assertRaises(ValueError):s.register('bad','short')
            g=Game();g.x,g.y=TARGETS[0];g.update(.02,set());s.save(a[0],g.snapshot());s.close()
            s=Store(p);self.assertEqual(s.load(a[0])['stage'],1);self.assertIsNone(s.load(b[0]));s.close()

if __name__=='__main__':unittest.main()
