"""V13 fictional energy arsenal, collectible upgrades and civilian panic."""
from dataclasses import dataclass
import math
from functools import lru_cache
import interiors as indoor

@dataclass(frozen=True)
class Weapon:
    name:str
    damage:int
    interval:float
    reach:float
    color:str
    width:float

WEAPONS=(Weapon('Ecto Blaster',26,.40,5.5,'#6ef9dc',.035),
         Weapon('Photon Lance',44,.55,7.5,'#60caff',.047),
         Weapon('Arc Repeater',19,.17,6.2,'#c7a0ff',.026),
         Weapon('Nova Rail',76,.95,9.,'#ffba62',.065))
# Exploration rewards, free, one per account. Accessible after Level 004.
LOCATIONS={'ghost_centre':1,'pharmacy':2,'electronics':3}

@lru_cache(maxsize=None)
def pickup_position(key):
    room=indoor.ROOMS[key]
    options=[(x+.5,y+.5) for x,y in indoor.cells(room) if math.dist((x+.5,y+.5),room.exit)>2.1
             and all(math.dist((x+.5,y+.5),p.pos)>.8 for p in indoor.population(room))
             and (x,y) in indoor.reachable(room)]
    return min(options,key=lambda p:math.dist(p,(6,6))) if options else None

class Arsenal:
    def __init__(self):self.owned={0};self.selected=0
    @property
    def weapon(self):return WEAPONS[self.selected]
    def pickup(self,key,pos):
        i=LOCATIONS.get(key)
        if i is None or i in self.owned:return False
        point=pickup_position(key)
        if point is None or math.dist(pos,point)>1.2:return False
        self.owned.add(i);return True  # Collecting never changes the equipped weapon.
    def select(self,i):
        if i not in self.owned:return False
        self.selected=i;return True
    def snapshot(self):return {'owned':sorted(self.owned),'selected':self.selected}
    def restore(self,data):
        self.owned={0}|{i for i in data.get('owned',[]) if isinstance(i,int) and 0<=i<len(WEAPONS)}
        self.selected=data.get('selected',0)
        if self.selected not in self.owned:self.selected=0

def flee(person,room,dt,ghost,others):
    """Run toward reachable cells away from danger, replan around obstacles."""
    person.moving=False;person.panicked=True
    person.panic_replan=getattr(person,'panic_replan',0)-dt
    if person.panic_replan<=0 or not person.route:
        blocked={(int(x),int(y)) for x,y in others}
        options=[p for p in indoor.cells(room) if p not in blocked and math.dist((p[0]+.5,p[1]+.5),room.exit)>1.25]
        options.sort(key=lambda p:math.dist((p[0]+.5,p[1]+.5),ghost.pos)-.25*math.dist((p[0]+.5,p[1]+.5),room.exit),reverse=True)
        person.route=[]
        for target in options[:20]:
            route=indoor.path(room,(int(person.x),int(person.y)),target,blocked)
            if route:person.route=route;break
        person.panic_replan=.55
    if person.route:
        target=person.route[0]
        if math.dist(person.pos,target)<.12:person.route.pop(0);return
        angle=math.atan2(target[1]-person.y,target[0]-person.x)
    else:angle=math.atan2(person.y-ghost.y,person.x-ghost.x)
    for off in (0,.45,-.45,.9,-.9,1.4,-1.4):
        a=angle+off;nx=person.x+math.cos(a)*3.65*dt;ny=person.y+math.sin(a)*3.65*dt
        if indoor.clear(room,nx,ny,others) and math.dist((nx,ny),room.exit)>1.05:
            person.x,person.y=nx,ny;person.facing=a;person.moving=True;return
