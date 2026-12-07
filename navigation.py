"""V15 weapon selection and obstacle-aware pedestrian GPS, independent of VTK."""
import math
from pursuit import GATES as CHASE_GATES
import heapq
from functools import lru_cache
import interiors as indoor
from combat import WEAPONS, LOCATIONS

STEP=.5

@lru_cache(maxsize=120000)
def clear(room,x,y):
    if room:
        return indoor.clear(indoor.ROOMS[room],x,y)
    from game import walkable
    return walkable(x,y)

def segment_clear(room,a,b):
    n=max(1,math.ceil(math.dist(a,b)/.10))
    return all(clear(room,a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n+1))

def point(cell):return cell[0]*STEP,cell[1]*STEP

@lru_cache(maxsize=80000)
def edge(room,a,b):return segment_clear(room,point(a),point(b))

def anchors(room,p):
    x,y=(round(v/STEP) for v in p)
    candidates=[(x+i,y+j) for i in range(-2,3) for j in range(-2,3)]
    return [c for c in candidates if math.dist(point(c),p)<=1.1 and segment_clear(room,p,point(c))]

def find_route(room,start,goal):
    """A* over half-unit cells. Every segment is checked against solid geometry."""
    if not clear(room,*start) or not clear(room,*goal):return ()
    if segment_clear(room,start,goal):return (start,goal)
    starts=anchors(room,start);ends=set(anchors(room,goal))
    if not starts or not ends:return ()
    cost={a:math.dist(start,point(a)) for a in starts};parent={a:None for a in starts}
    heap=[(v+math.dist(point(a),goal),v,a) for a,v in cost.items()];heapq.heapify(heap)
    while heap:
        _,d,a=heapq.heappop(heap)
        if d>cost[a]+1e-8:continue
        if a in ends:
            raw=[goal]
            while a is not None:raw.append(point(a));a=parent[a]
            raw.append(start);raw.reverse()
            # Collapse only segments that are actually traversable, not straight lines through walls.
            result=[raw[0]];i=0
            while i<len(raw)-1:
                j=len(raw)-1
                while j>i+1 and not segment_clear(room,raw[i],raw[j]):j-=1
                if math.dist(raw[i],raw[j])>1e-6:result.append(raw[j])
                i=j
            return tuple(result)
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
            b=(a[0]+dx,a[1]+dy);nd=d+STEP*math.hypot(dx,dy)
            if nd>=cost.get(b,math.inf) or not edge(room,a,b):continue
            cost[b]=nd;parent[b]=a;heapq.heappush(heap,(nd+math.dist(point(b),goal),nd,b))
    return ()

class GPS:
    def __init__(self):self.key=None;self.origin=None;self.route=();self.kind=None
    def update(self,g):
        self.kind='spy' if getattr(g,'chase_active',False) else 'hospital' if g.needs_hospital else 'weapon' if g.horror_active and g.weapon_destination and not g.horror.enemies and not g.mansion.guards else 'spy' if g.invasion_active and not g.invasion.completed else 'spy' if g.mansion_active and not g.mansion.completed and not g.mansion.guards else 'spy' if g.spy_active and not g.spy.completed else 'agency' if g.agency_active and not g.agency.completed else None
        if not self.kind or g.driving.campus or g.target is None:
            self.key=None;self.route=();return self.route
        goal=tuple(g.target);pos=(g.x,g.y);key=(g.room,goal,self.kind)
        if getattr(g,"chase_driving",False):
            self.route=(pos,goal);return self.route
        if self.key!=key or self.origin is None or math.dist(pos,self.origin)>.30:
            self.key=key;self.origin=pos;self.route=find_route(g.room,pos,goal)
        return self.route
    @property
    def distance(self):return sum(math.dist(a,b) for a,b in zip(self.route,self.route[1:]))
    def next_point(self,pos):
        return next((p for p in self.route[1:] if math.dist(pos,p)>.30),self.route[-1] if self.route else None)
    def instruction(self,g,angle):
        if not self.kind:return ''
        pos=(g.x,g.y);goal=g.target
        if goal is None:return ''
        distance=math.dist(pos,goal)
        if not g.room and g.in_ridgeview and goal==indoor.ROOMS['ridge_station'].approach and distance<.95:return 'ARRIVED - F to enter rail station'
        if g.room in ('central_station','ridge_station') and goal==g.people[0].pos and distance<1.45:return 'ARRIVED - F to board train'
        if self.kind=='spy':
            from invasion import DIAMOND_ROOM, DIAMOND_POS
            if g.invasion_active and not g.invasion.diamond and g.room==DIAMOND_ROOM and goal==DIAMOND_POS and distance<=1.2:return 'ARRIVED - F to collect Protection Diamond'
            if getattr(g,'chase_active',False) and not g.room and g.in_ridgeview:
                c=g.spy.pursuit
                if not c.in_car and distance<2.2:return 'ARRIVED - F to enter mission car'
                if c.cleared:return 'Stop car - F to exit'
                if c.in_car:return f'CHASE CHECKPOINT {c.gate+1}/{len(CHASE_GATES)} - {distance:.1f} m'
            if g.room=='voss_lab' and g.spy.stage in (3,7) and distance<1.15:return 'ARRIVED - F to inspect equipment'
            if g.room and distance<1.3:return 'ARRIVED - F to interact'
            if not g.room and distance<.95:return 'ARRIVED - F to enter building'
        elif self.kind=='weapon':
            if g.room==g.weapon_destination and distance<=1.2:return 'ARRIVED - F to collect weapon'
            if g.room and g.room!=g.weapon_destination and distance<1.35:return 'ARRIVED - F to exit building'
            if not g.room and distance<.95:return 'ARRIVED - F to enter building'
        elif self.kind=='agency':
            if g.room=='agency' and distance<1.45:return 'ARRIVED - F to meet the Chief'
            if g.room and g.room!='agency' and distance<1.35:return 'ARRIVED - F to exit building'
            if not g.room and distance<.95:return 'ARRIVED - F to enter headquarters'
        else:
            if g.room=='hospital' and distance<1.45:return 'ARRIVED - F to receive treatment'
            if g.room and g.room!='hospital' and distance<1.35:return 'ARRIVED - F to exit building'
            if not g.room and distance<.95:return 'ARRIVED - F to enter hospital'
        p=self.next_point(pos)
        if not p:return 'Route unavailable - move to open space'
        b=(math.atan2(p[1]-g.y,p[0]-g.x)-angle+math.pi)%(2*math.pi)-math.pi
        direction='GO STRAIGHT' if abs(b)<math.pi/5 else 'TURN AROUND' if abs(b)>3*math.pi/4 else 'TURN LEFT' if b>0 else 'TURN RIGHT'
        return f'{direction} / {self.distance:.1f} m by path'

# The menu shares these bounds with the HUD; VTK coordinates start at bottom left.
MENU_ROWS=(.65,.53,.41,.29)
def menu_choice(x,y):
    if .29<=x<=.71:
        for i,cy in enumerate(MENU_ROWS):
            if abs(y-cy)<=.048:return i
        if .15<=y<=.205:return -1
    return None
