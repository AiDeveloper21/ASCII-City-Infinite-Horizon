"""Level 004: fictional spectral equipment, mission progression and ghost AI."""
from dataclasses import dataclass
import math
import interiors as indoor

CENTRE='ghost_centre'
CENTRE_BOUNDS=(8.75,1.4,11.4,4.5)
SITES=('hotel','residence','motors')
NAMES=('Lobby Phantom','Restless Shade','Showroom Wraith')
MAX_HP=(80,100,120)
REWARD=(125,110)  # each successfully contained ghost


def sight(room,a,b):
    """The fictional beam and spectral attacks cannot cross furniture."""
    n=max(1,math.ceil(math.dist(a,b)/.15))
    return all(indoor.clear(room,a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,r=.04) for i in range(1,n))

@dataclass
class Ghost:
    x:float
    y:float
    hp:int
    maximum:int
    kind:int
    state:str='HAUNT'
    attack_wait:float=0.
    route:list=None
    replan:float=0.
    @property
    def pos(self):return self.x,self.y
    @property
    def weak(self):return self.hp<=20
    def update(self,room,dt,player,people,rng):
        self.attack_wait=max(0,self.attack_wait-dt);self.replan-=dt
        dist=math.dist(self.pos,player);visible=sight(room,self.pos,player)
        self.state='WEAKENED' if self.weak else 'ATTACK' if dist<1.6 and visible else 'CHASE' if dist<6 else 'HAUNT'
        if self.state=='ATTACK':
            if self.attack_wait==0:
                self.attack_wait=1.25;return 7+3*self.kind
            return 0
        if self.weak and dist>1.5:return 0  # subdued, waits for containment
        if self.weak:return 0
        others=list(people)+[player]
        # Use a reachable cell near the player, or a wandering destination.
        if self.replan<=0 or not self.route:
            choices=[(x,y) for x,y in indoor.cells(room) if indoor.clear(room,x+.5,y+.5,others)]
            if choices:
                if self.state=='CHASE':choices.sort(key=lambda p:math.dist((p[0]+.5,p[1]+.5),player))
                else:rng.shuffle(choices)
                for goal in choices[:12]:
                    route=indoor.path(room,(int(self.x),int(self.y)),goal,())
                    if route:self.route=route;break
            self.replan=.65
        if self.state=='CHASE' and visible:
            tx,ty=player
        elif self.route:tx,ty=self.route[0]
        else:return 0
        dx,dy=tx-self.x,ty-self.y;d=math.hypot(dx,dy)
        if d<.06:
            if self.route:self.route.pop(0)
            return 0
        angle=math.atan2(dy,dx);step=min(d,(1.30+.28*self.kind)*dt)
        for offset in (0,.5,-.5,1.,-1.,1.5,-1.5):
            x=self.x+math.cos(angle+offset)*step;y=self.y+math.sin(angle+offset)*step
            if indoor.clear(room,x,y,others):self.x,self.y=x,y;break
        return 0

class Hunt:
    def __init__(self):
        self.joined=False;self.captured=0;self.deposited=False;self.ghost=None
        self.cooldown=0.;self.flash=0.;self.event='';self.beam_end=None;self.shots=0
    @property
    def completed(self):return self.deposited
    @property
    def destination(self):return None if self.completed else CENTRE if not self.joined or self.captured==3 else SITES[self.captured]
    @property
    def instruction(self):
        if self.completed:return 'All three ghosts secured'
        if not self.joined:return 'Join Ghost Buster Centre'
        if self.captured==3:return 'Return cylinders to centre'
        return 'Hunt '+NAMES[self.captured]
    @property
    def progress(self):return (int(self.joined)+self.captured+int(self.deposited))/5
    def spawn(self,key,player,people):
        self.ghost=None;self.flash=0.;self.cooldown=0.;self.beam_end=None
        if not self.joined or self.captured>=3 or key!=self.destination:return
        room=indoor.ROOMS[key]
        choices=[(x+.5,y+.5) for x,y in indoor.cells(room) if indoor.clear(room,x+.5,y+.5,[player]+list(people)) and (x,y) in indoor.reachable(room)]
        if choices:
            x,y=max(choices,key=lambda p:math.dist(p,player));hp=MAX_HP[self.captured];self.ghost=Ghost(x,y,hp,hp,self.captured)
    def train(self):
        if not self.joined:self.joined=True;return 'Agent enrolled. Ecto blaster and 3 cylinders issued.'
        if self.captured==3 and not self.deposited:self.deposited=True;return 'MISSION PASSED: All three cylinders secured!'
        return None
    def fire(self,key,player):
        g=self.ghost
        if not g or self.cooldown>0:return False
        self.cooldown=.45;self.flash=.17;self.beam_end=g.pos;self.shots+=1
        if math.dist(player,g.pos)<=5.5 and sight(indoor.ROOMS[key],player,g.pos):
            g.hp=max(1,g.hp-20);self.event='Ghost weakened! Press G nearby.' if g.weak else 'Ecto pulse hit!'
        else:self.event='Out of range or blocked. Move closer.';self.beam_end=None
        return True
    def capture(self,key,player):
        g=self.ghost
        if not g:return False
        if not g.weak:self.event='Weaken the ghost first.';return False
        if math.dist(player,g.pos)>1.9 or not sight(indoor.ROOMS[key],player,g.pos):self.event='Move closer to capture.';return False
        self.captured+=1;self.ghost=None;self.flash=0.;self.beam_end=None
        self.event=f'Cylinder {self.captured}/3 sealed! +125 CR / +110 XP';return True
    def snapshot(self):return dict(joined=self.joined,captured=self.captured,deposited=self.deposited)
    def restore(self,d):
        self.joined=bool(d.get('joined',False));self.captured=max(0,min(3,int(d.get('captured',0)))) if self.joined else 0
        self.deposited=bool(d.get('deposited',False)) and self.captured==3
