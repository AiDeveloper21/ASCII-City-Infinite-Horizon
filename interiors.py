"""Shared interior floor plans, solid furniture and local NPC simulation."""
from dataclasses import dataclass
from collections import deque
from functools import lru_cache
import math

WIDTH, DEPTH = 12., 10.
RADIUS = .39
SPAWN = (6., 8.2)
EXIT = (6., 9.35)
APARTMENT_RESIDENT=(6.5,3.05)
# type, x, y, width, depth. Each is a solid footprint.
@dataclass(frozen=True)
class Room:
    name: str
    door: tuple
    approach: tuple
    facing: float
    floor: str
    accent: str
    furniture: tuple
    staff: tuple
    campus: bool=False
    width: float=WIDTH
    depth: float=DEPTH
    @property
    def spawn(self):return (self.width/2,self.depth-1.8)
    @property
    def exit(self):return (self.width/2,self.depth-.65)


ROOMS = {
 'ghost_centre': Room('Ghost Buster Centre',(10.05,4.56),(10.05,5.28),math.pi/2,'#a0aab0','#28596a',(
    ('desk',6,2.2,3.5,1.0),('locker',2,1.3,2.2,.8),('shelf',10,1.3,2.2,.8),('containment',2.1,5.0,2.0,1.0),('containment',9.9,5.0,2.0,1.0),('sofa',2.1,7.5,2.0,.8)),('Ghost Commander','Welcome to the spectral response centre.')),
 'cafe': Room('Horizon Cafe',(15,5.08),(14.5,5.55),math.pi/2,'#b6926d','#26766d',(
    ('counter',6,2.15,5.7,1.0),('coffee',6,.45,4.8,.45),('table',2.5,4.4,1.7,1.5),('table',9.5,4.4,1.7,1.5),('booth',2.3,7.0,2.2,1.0),('booth',9.7,7,2.2,1.0)),('Barista','Welcome! Take a look around.')),
 'hotel': Room('Metro Hotel',(25,5.08),(25,5.85),math.pi/2,'#c2b6a4','#344e74',(
    ('reception',6,2.2,5.0,1.0),('sofa',2.0,4.4,2.2,1.1),('sofa',10,4.4,2.2,1.1),('lowtable',2,6.2,1.4,.85),('lowtable',10,6.2,1.4,.85),('shelf',10.4,1.0,2.2,.65)),('Receptionist','Welcome to Metro Hotel.')),
 'market': Room('City Market',(15,11.92),(15,11.2),-math.pi/2,'#d4d0bc','#ad633b',(
    ('checkout',6,2.2,3.7,1.0),('shelf',2.2,3.0,2.0,.9),('shelf',9.8,3.0,2.0,.9),('shelf',2.2,5.4,2.0,.9),('shelf',9.8,5.4,2.0,.9),('produce',2.2,7.5,2.0,.9),('produce',9.8,7.5,2.0,.9)),('Cashier','Fresh produce is on the shelves.')),
 'motors': Room('Nova Motors',(25.5,11.92),(25.8,11.2),-math.pi/2,'#9fa9aa','#255d78',(
    ('reception',6,2.2,4.2,1.0),('displaycar',2.6,5.4,3.15,1.5),('displaycar',9.4,5.4,3.15,1.5),('shelf',2,1.0,2.0,.65),('shelf',10,1.0,2.0,.65)),('Sales adviser','Our display cars are not for driving yet.')),
 'residence': Room('Park Residence',(4.5,11.92),(3.35,11.35),-math.pi/2,'#b6926d','#55765e',(
    ('desk',6,2.2,3.0,1.0),('bed',2.3,3.0,2.3,1.6),('sofa',9.7,3.0,2.1,1.0),('lowtable',9.7,5,1.5,.8),('wardrobe',1.1,6.5,1.0,2.0),('kitchen',10.4,7.7,2.2,.8)),('Resident','Make yourself comfortable in the lounge.')),
 'safehouse': Room('Safehouse',(29.75,17.92),(29.75,17.3),-math.pi/2,'#b78f66','#377f6f',(
    ('desk',6,2.2,3.3,1.0),('bed',2.3,3.4,2.3,1.6),('sofa',9.7,3.4,2.1,1.0),('lowtable',9.7,5.3,1.5,.8),('locker',1.0,6.7,1.0,2.0),('shelf',10.3,7.4,2.0,.8)),('Caretaker','Your progress is saved automatically.')),
 'academy': Room('Driving Academy Office',(43,4.92),(43,5.72),-math.pi/2,'#c0c8c5','#285c70',(
    ('reception',6,2.2,4.4,1.0),('desk',2.4,4.6,2.2,.9),('desk',9.6,4.6,2.2,.9),('sofa',2.4,7.1,2.2,1.0),('sofa',9.6,7.1,2.2,1.0),('shelf',10,1.0,2.0,.65)),('Administrator','The training course is outside. Drive safely.'),True)
}

def clear(room,x,y,others=(),r=RADIUS):
    if not (.18+r<=x<=room.width-.18-r and .18+r<=y<=room.depth-.18-r):return False
    for _,fx,fy,w,d in room.furniture:
        if abs(x-fx)<w/2+r and abs(y-fy)<d/2+r:return False
    return all(math.dist((x,y),p)>=2*r-1e-9 for p in others)

@lru_cache(maxsize=128)
def cell_set(room):
    return frozenset((x,y) for x in range(1,int(room.width)-1) for y in range(1,int(room.depth)-1) if clear(room,x+.5,y+.5))

def cells(room):
    return sorted(cell_set(room))

@lru_cache(maxsize=128)
def reachable(room):
    """Flood fill from the entrance once per immutable room layout."""
    valid=cell_set(room);start=tuple(map(int,room.spawn));seen={start};q=deque([start])
    while q:
        x,y=q.popleft()
        for n in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if n in valid and n not in seen:seen.add(n);q.append(n)
    return frozenset(seen & valid)


def path(room,start,goal,blocked):
    valid=cell_set(room)-set(blocked);q=deque([start]);parent={start:None}
    while q:
        p=q.popleft()
        if p==goal:
            result=[]
            while p!=start:result.append((p[0]+.5,p[1]+.5));p=parent[p]
            return result[::-1]
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            n=(p[0]+dx,p[1]+dy)
            if n in valid and n not in parent:parent[n]=p;q.append(n)
    return []

@dataclass
class Person:
    x:float
    y:float
    color:str
    role:str
    dialogue:str
    stationary:bool=False
    facing:float=math.pi/2
    moving:bool=False
    route:list=None
    wait:float=0.
    stalled:float=0.
    @property
    def pos(self):return self.x,self.y
    def update(self,room,dt,rng,others):
        self.moving=False
        if self.stationary:return
        if self.wait>0:self.wait-=dt;return
        if not self.route:
            options=[p for p in cells(room) if math.dist((p[0]+.5,p[1]+.5),room.exit)>1.7 and p[1]>=3]
            self.route=path(room,(int(self.x),int(self.y)),rng.choice(options),{(int(x),int(y)) for x,y in others})
            if not self.route:self.wait=.35;return
        tx,ty=self.route[0];dx,dy=tx-self.x,ty-self.y;dist=math.hypot(dx,dy)
        if dist<.05:self.route.pop(0);return
        step=min(dist,1.05*dt);angle=math.atan2(dy,dx)
        for turn in (0,.5,-.5,1.,-1.):
            nx,ny=self.x+math.cos(angle+turn)*step,self.y+math.sin(angle+turn)*step
            if math.dist((nx,ny),room.exit)>1.05 and clear(room,nx,ny,others):
                self.x,self.y=nx,ny;self.facing=angle+turn;self.moving=True;self.stalled=0 if turn==0 else self.stalled+dt;break
        else:self.stalled+=dt
        if self.stalled>.55:self.route=[];self.stalled=0;self.wait=.25

def population(room):
    people=[]
    specs=[((6,1.25),'#b28a5e',*room.staff,True),((4.5,4.5),'#8c9ebf','Visitor','Good to see another face here.',False),((7.5,6.5),'#af756c','Visitor','Enjoy exploring the city.',False)]
    if room.name=='Horizon Hospital':specs[0]=((6,1.25),'#e2e7e5',*room.staff,True);specs[1]=((4.5,4.5),'#65a9a6','Nurse','The doctor can restore your health.',False)
    if room.name=='Meridian Intelligence HQ':
        specs=[((6,1.25),'#283a51',*room.staff,True),((4.5,4.5),'#425d6c','Intelligence Analyst','The Chief is expecting you.',False),((7.5,6.5),'#37414d','Security Officer','Welcome to Meridian.',False)]
    if room.name=='Voss Applied Science':
        specs=[((6,1.25),'#d8dfe0',*room.staff,True),((4.5,4.5),'#718794','Research Assistant','Dr. Voss is testing a new energy source.',False),((7.5,6.5),'#465b64','Lab Technician','The reactor is restricted to staff.',False)]
    for preferred,color,role,dialogue,stationary in specs:
        options=[(x+.5,y+.5) for x,y in cells(room) if math.dist((x+.5,y+.5),room.spawn)>1.5 and math.dist((x+.5,y+.5),room.exit)>1.7 and clear(room,x+.5,y+.5,[p.pos for p in people])]
        # Staff must be reachable from the entrance, rather than trapped behind furniture.
        options=[p for p in options if (int(p[0]),int(p[1])) in reachable(room)]
        preferred=(preferred[0]*room.width/WIDTH,preferred[1]*room.depth/DEPTH)
        x,y=min(options,key=lambda p:math.dist(p,preferred))
        people.append(Person(x,y,color,role,dialogue,stationary))
    return people
