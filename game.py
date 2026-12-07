"""Real-time mission simulation, independent from the graphical interface."""
from collections import deque
from dataclasses import dataclass
import math
import random
import interiors as indoor
from courier import Courier, traffic_population, REWARD
from ghosthunt import Hunt, CENTRE, CENTRE_BOUNDS, REWARD as HUNT_REWARD
from district import BOUNDS, TREE_BOUNDS, CITY_WIDTH, CITY_HEIGHT
from horror import Horror, HOSPITAL, REWARD as HORROR_REWARD
from agency import AGENCY, Appointment, REWARD as AGENCY_REWARD, APPOINTMENT, BRIEFING
from spy import Spy, HOME, AWAY, LAB, TRAIN, CONSOLE, CORE, SOLIDS, away, extra_walkable, REWARD as SPY_REWARD
from invasion import Invasion, ALLIES, HEALER, DIAMOND_ROOM, DIAMOND_POS, REWARD as INVASION_REWARD
from mansion import Mansion, FLOORS, STAIR, PORTAL, CREATURES, REWARD as ESTATE_REWARD
from pursuit import DEPOT, PARCEL, START as CHASE_START, RIDGE_BOUNDS
from combat import WEAPONS, LOCATIONS, pickup_position, flee
from driving import Driving, SCHOOL, CAMPUS, ENTRY, EXIT, INSTRUCTOR, CONES, car_hits

W, H = CITY_WIDTH, CITY_HEIGHT
SPAWN = (3.5, 3.5)
# Building exterior, apartment is a walkable interior with a single exit.
BUILDINGS = [(12,1,18,5),(21,1,29,5),(12,12,18,16),(22,12,29,16),(2,12,7,16)]
APT_WALLS = [(1,1,8,1.25),(1,1,1.25,7),(7.75,1,8,7),
             (1,6.75,4,7),(5,6.75,8,7)]
# Shared render/physics positions for parked cars and public landscaping.
CARS = [(13,6.35,'#b62d43'),(16,6.35,'#e5e9ed'),(24,11.25,'#245ca1'),(5,11.25,'#d6a238')]
CAR_WALLS = [(x-1.07,y-.54,x+1.07,y+.54) for x,y,_ in CARS]
PLAZA = (10,18.65)
SCENERY = [(9.05,17.9,10.95,19.4)]
APT_FURNITURE=[(1.5,1.525,3.5,2.375),(5.8,4.15,7.4,5.05),(5.8,1.475,7.4,2.125)]
WALLS = SOLIDS + TREE_BOUNDS + BOUNDS + [CENTRE_BOUNDS] + BUILDINGS + APT_WALLS + APT_FURNITURE + [(28,18,31.5,19.6)] + CAR_WALLS + SCENERY
RADIUS = .39

# Street route leads through the apartment door, along the boulevard, to safehouse.
TARGETS = [(4.5,7.45),(9.5,8.5),(17.5,9.5),(25.5,10.5),(30,17.6)]
OBJECTIVES = ['Leave the apartment','Reach street marker 1','Reach street marker 2',
              'Reach street marker 3','Reach the safehouse']
CREDITS, XP = 125, 110


def walkable(x,y,r=RADIUS):
    if not ((r <= x <= W-r and r <= y <= H-r) or extra_walkable(x,y,r)):
        return False
    for x1,y1,x2,y2 in WALLS:
        if x+r>x1 and x-r<x2 and y+r>y1 and y-r<y2:
            return False
    return math.dist((x,y),indoor.APARTMENT_RESIDENT)>=r+RADIUS-1e-9


def cell_ok(p):
    x,y=p
    return walkable(x+.5,y+.5)


def pathfind(start,goal,blocked=()):
    if not cell_ok(start) or not cell_ok(goal): return []
    queue=deque([start]); parent={start:None}
    while queue:
        p=queue.popleft()
        if p==goal:
            out=[]
            while p!=start:
                out.append((p[0]+.5,p[1]+.5)); p=parent[p]
            return out[::-1]
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            n=(p[0]+dx,p[1]+dy)
            if n not in parent and cell_ok(n) and n not in blocked:
                parent[n]=p; queue.append(n)
    return []


@dataclass
class Agent:
    x:float
    y:float
    color:str
    kind:str='civilian'
    speed:float=1.45
    route:tuple=()
    index:int=0
    path:list=None
    facing:float=0
    wait:float=0

    moving:bool=False
    stalled:float=0

    def update(self,dt,rng,others,traffic=()):
        self.moving=False
        if self.wait>0:
            self.wait-=dt; return
        if not self.path:
            if self.route:
                goal=self.route[self.index%len(self.route)]; self.index+=1
            else:
                goal=rng.choice(PUBLIC_CELLS)
            # Route around occupied cells when possible; local avoidance handles
            # moving obstacles between grid centers.
            blocked={(int(x),int(y)) for x,y in others}
            self.path=pathfind((int(self.x),int(self.y)),goal,blocked)
            if not self.path:
                self.wait=.35; return
        tx,ty=self.path[0]; dx=tx-self.x;dy=ty-self.y;dist=math.hypot(dx,dy)
        if dist<.04:
            self.path.pop(0)
            if not self.path:self.wait=.3 if self.route else rng.uniform(.4,1.6)
            return
        step=min(dist,self.speed*dt); angle=math.atan2(dy,dx)
        # Prefer the intended direction, then try a short side-step.
        for turn in (0,.6,-.6,1.1,-1.1,1.57,-1.57):
            nx=self.x+math.cos(angle+turn)*step;ny=self.y+math.sin(angle+turn)*step
            if clear_position(nx,ny,others,traffic):
                self.x,self.y=nx,ny;self.facing=angle+turn;self.moving=True
                self.stalled=0 if turn==0 else self.stalled+dt
                break
        else:self.stalled+=dt
        if self.stalled>.65:
            self.path=[];self.wait=rng.uniform(.12,.35);self.stalled=0


def clear_position(x,y,others,traffic=()):
    return walkable(x,y) and all(math.hypot(x-ox,y-oy)>=2*RADIUS-1e-9 for ox,oy in others) and not any(c.hits(x,y,RADIUS) for c in traffic)


PUBLIC_CELLS=[(x,y) for y in range(7,H-1) for x in range(1,W-1) if cell_ok((x,y))]


class Game:
    def __init__(self,data=None,seed=None):
        self.x,self.y=SPAWN;self.stage=0;self.credits=0;self.xp=0;self.health=100
        self.elapsed=0.;self.facing=math.pi/2;self.moving=False
        self.rng=random.Random(seed)
        self.driving=Driving()
        self.courier=Courier();self.traffic=traffic_population();self.hunt=Hunt();self.horror=Horror();self.agency=Appointment();self.spy=Spy();self.mansion=Mansion();self.invasion=Invasion()
        self.room=None;self.people=[];self.return_pos=None;self.interaction_message="";self.dialogue_until=0.
        self.agents=[Agent(9.5,6.5,'#dcad63'),Agent(19.5,7.5,'#d98b8d',speed=1.6),
                     Agent(11.5,17.5,'#8fd1a5'),Agent(26.5,6.5,'#ae9de7',speed=1.3),
                     Agent(20.5,17.5,'#e5ba86'),Agent(28.5,8.5,'#86b9db',speed=1.5),
                     Agent(30.5,6.5,'#428bea','police',1.9,((30,8),(20,8),(20,17),(30,17),(30,6)))]
        self.agents.extend([Agent(10.5,30.5,'#9db49b'),Agent(21.5,30.5,'#c19c86'),Agent(16.5,29.5,'#7294b8')])
        self.agents.extend([Agent(82.5,21.5,"#bd916c",route=((86,23),(82,21),(85,13))),Agent(95.5,22.5,"#819ca5",route=((99,22),(94,25),(95,22))),Agent(90.5,10.5,"#a48aab",route=((92,11),(94,10),(90,11)))])
        if data:self.restore(data)
        # Old saves may lie in newly solid scenery or an NPC spawn.
        # Relocate only if necessary, preserving mission state and rewards.
        if self.room:return
        if self.spy_active and self.spy.stage==5 and self.spy.pursuit.in_car:
            self.x,self.y=self.spy.pursuit.car.pos;self.facing=self.spy.pursuit.car.heading;return
        if self.driving.campus:
            if self.driving.in_car:self.x,self.y=self.driving.x,self.driving.y
            elif not self.campus_clear(self.x,self.y):self.x,self.y=ENTRY
        elif not clear_position(self.x,self.y,[(a.x,a.y) for a in self.agents]):
            candidates=[(x+.5,y+.5) for x,y in ((x,y) for lo,hi,depth in ((0,W,68),(RIDGE_BOUNDS[0],RIDGE_BOUNDS[2],RIDGE_BOUNDS[3])) for x in range(lo,hi) for y in range(depth))
                        if clear_position(x+.5,y+.5,[(a.x,a.y) for a in self.agents])]
            self.x,self.y=min(candidates,key=lambda p:math.hypot(p[0]-self.x,p[1]-self.y))

        if self.invasion_active and not self.driving.campus:
            for e in self.street_creatures:
                others=[(self.x,self.y)]+[(a.x,a.y) for a in self.agents]+[q.pos for q in self.street_creatures if q is not e]
                if not clear_position(e.x,e.y,others,self.traffic):
                    for radius in (.8,1.6,2.4,3.2):
                        candidates=[(e.x+radius*math.cos(i*math.pi/8),e.y+radius*math.sin(i*math.pi/8)) for i in range(16)]
                        point=next((p for p in candidates if away(*p)==self.in_ridgeview and clear_position(*p,others,self.traffic)),None)
                        if point is not None:e.x,e.y=point;break

    @property
    def completed(self):return self.stage==len(TARGETS)

    def restore(self,d):
        x,y=float(d['x']),float(d['y'])
        if math.isfinite(x) and math.isfinite(y) and ((0<=x<=CAMPUS[2] and 0<=y<=68) or away(x,y)):self.x,self.y=x,y
        self.stage=max(0,min(len(TARGETS),int(d['stage'])))
        self.credits=CREDITS if self.completed else 0;self.xp=XP if self.completed else 0
        self.elapsed=max(0,float(d.get('elapsed',0)))
        if self.completed:
            self.driving.restore(d.get('driving',{}))
            if self.driving.stage==4:
                self.credits+=CREDITS;self.xp+=XP
                self.courier.restore(d.get('courier',{}))
                if self.courier.completed:
                    self.credits+=REWARD[0];self.xp+=REWARD[1]
                    self.hunt.restore(d.get('hunt',{}));self.credits+=self.hunt.captured*HUNT_REWARD[0];self.xp+=self.hunt.captured*HUNT_REWARD[1]
                    self.health=max(1,min(100,int(d.get('health',100))))
                    if self.hunt.completed:
                        self.horror.restore(d.get('horror',{}));self.credits+=self.horror.captured*HORROR_REWARD[0];self.xp+=self.horror.captured*HORROR_REWARD[1]
        if self.horror.completed and self.horror_active:
            self.agency.restore(d.get('agency',{}))
            if self.agency.completed:
                self.credits+=AGENCY_REWARD[0];self.xp+=AGENCY_REWARD[1];self.spy.restore(d.get("spy",{}))
                if self.spy.rewarded:
                    self.credits+=SPY_REWARD[0];self.xp+=SPY_REWARD[1];self.mansion.restore(d.get("mansion",{}))
                    if self.mansion.completed:
                        self.credits+=ESTATE_REWARD[0];self.xp+=ESTATE_REWARD[1];self.invasion.restore(d.get("invasion",{}))
                        if self.invasion.completed:self.credits+=INVASION_REWARD[0];self.xp+=INVASION_REWARD[1]
        room=d.get('room')
        if room in FLOORS and (not self.mansion_active or self.mansion.stage<2 or FLOORS.index(room)>self.mansion.stage-2):room=None
        if room==TRAIN and (not self.spy_active or not self.spy.destination):room=None
        if isinstance(room,str) and room in indoor.ROOMS and not self.driving.in_car and indoor.ROOMS[room].campus==self.driving.campus:
            self.room=room;self.people=indoor.population(indoor.ROOMS[room]);self.return_pos=indoor.ROOMS[room].approach
            layout=indoor.ROOMS[room]
            old_layout=layout.width!=indoor.WIDTH and d.get('version',0)<11
            self.x,self.y=(x,y) if not old_layout and indoor.clear(layout,x,y,[p.pos for p in self.people]) else layout.spawn
            if self.agency_active and room==AGENCY:self.agency.enter()
            if self.hunt_active:self.active_hunt.spawn(room,(self.x,self.y),[p.pos for p in self.people])
            if room in FLOORS:self.setup_mansion_room()
            if self.invasion_active:self.invasion.setup_people(room,self.people)

    def snapshot(self):
        return dict(version=13,invasion=self.invasion.snapshot(),mansion=self.mansion.snapshot(),spy=self.spy.snapshot(),agency=self.agency.snapshot(),horror=self.horror.snapshot(),hunt=self.hunt.snapshot(),courier=self.courier.snapshot(),room=self.room,x=self.x,y=self.y,stage=self.stage,credits=self.credits,
                    xp=self.xp,elapsed=self.elapsed,health=self.health,level=9 if self.invasion_active else 8 if self.mansion_active else 7 if self.spy_active else 6 if self.agency_active else 5 if self.horror_active else 4 if self.hunt_active else 3 if self.driving.stage==4 and not self.driving.campus else 2 if self.completed else 1, driving=self.driving.snapshot(),
                    unlocked_level=10 if self.invasion_active and self.invasion.completed else 9 if self.mansion_active and self.mansion.completed else 8 if self.spy_active and (self.spy.completed or self.spy.rewarded) else 7 if self.agency_active and self.agency.completed else 6 if self.horror.completed and self.horror_active else 5 if self.hunt.completed else 4 if self.courier.completed else 3 if self.driving.stage==4 else 2 if self.completed else 1)

    @property
    def courier_active(self):return self.completed and self.driving.stage==4 and not self.driving.campus

    @property
    def hunt_active(self):return self.courier_active and self.courier.completed

    @property
    def horror_active(self):return self.hunt_active and self.hunt.completed

    @property
    def agency_active(self):return self.horror_active and self.horror.completed

    @property
    def spy_active(self):return self.agency_active and self.agency.completed

    @property
    def mansion_active(self):return self.spy_active and self.spy.completed

    @property
    def invasion_active(self):return self.mansion_active and self.mansion.completed

    @property
    def street_creatures(self):
        return self.invasion.encounter(self.in_ridgeview) if self.invasion_active and not self.room and not self.driving.campus else []

    def setup_mansion_room(self):
        self.people=[]
        if self.room==FLOORS[2]:
            self.people=[indoor.Person(14.5,3.4,"#d8dfe0","Dr. Voss","The portal is opening!",True)]
        self.mansion.spawn(self.room)
        if not indoor.clear(indoor.ROOMS[self.room],self.x,self.y,[p.pos for p in self.people]+[e.pos for e in self.mansion.guards]+(list(CREATURES) if self.room==FLOORS[2] and self.mansion.completed else [])):self.x,self.y=indoor.ROOMS[self.room].spawn

    @property
    def in_ridgeview(self):
        return (self.room in __import__('spy').BUILDINGS or self.room in FLOORS) if self.room else away(self.x,self.y)

    @property
    def room_exit(self):return indoor.ROOMS[self.room].exit if self.room else None

    def spy_destination(self):
        if self.spy.stage in (0,8) or self.spy.completed:return AGENCY
        if self.spy.stage==4:return DEPOT
        if self.spy.stage==1:return AWAY if self.in_ridgeview else HOME
        return LAB

    def spy_target(self,key):
        if self.room==TRAIN:return None
        if self.in_ridgeview and key not in __import__('spy').BUILDINGS:key=AWAY
        elif not self.in_ridgeview and key in __import__('spy').BUILDINGS:key=HOME
        if self.room:
            if self.room!=key:return self.room_exit
            if key==LAB and self.spy.stage in (3,7):return CONSOLE if self.spy.stage==3 else CORE
            if key==DEPOT and self.spy.stage==4:return PARCEL
            if key==DIAMOND_ROOM and self.invasion_active and not self.invasion.diamond:return DIAMOND_POS
            return self.people[0].pos
        return indoor.ROOMS[key].approach

    def board_train(self,key):
        self.spy.destination=AWAY if key==HOME else HOME;self.spy.remaining=8.
        self.enter_room(TRAIN);self.interaction_message='Intercity Express: travelling to '+('Ridgeview' if key==HOME else 'Meridian City');return True

    @property
    def active_hunt(self):return self.horror if self.horror_active else self.hunt

    @property
    def needs_hospital(self):
        # Mansion combat has its own checkpoint recovery; J remains voluntary.
        if self.room in FLOORS and self.mansion.guards:return self.health<100 and self.horror.hospital_requested
        return self.horror_active and self.health<100 and (self.health<=35 or self.horror.hospital_requested)

    def request_hospital(self):
        if self.horror_active and self.health<100:
            self.horror.hospital_requested=not self.horror.hospital_requested
            self.horror.event='Hospital route enabled.' if self.horror.hospital_requested else 'Mission route resumed.'
            return True
        return False

    @property
    def chase_active(self):return self.spy_active and self.spy.stage==5

    @property
    def chase_driving(self):return self.chase_active and self.spy.pursuit.in_car

    @property
    def target(self):
        if self.chase_active:
            return self.spy.pursuit.target if not self.room and self.in_ridgeview else self.spy_target(DEPOT) if not self.room or not self.in_ridgeview else self.room_exit
        if self.needs_hospital:
            if self.spy_active and (self.in_ridgeview or self.room==TRAIN):return self.spy_target(HOSPITAL)
            if self.room:return self.people[0].pos if self.room==HOSPITAL else self.room_exit
            return indoor.ROOMS[HOSPITAL].approach
        if self.horror_active:
            h=self.horror
            if self.weapon_destination and not h.enemies and not self.mansion.guards:
                key=self.weapon_destination
                if self.spy_active and (self.in_ridgeview or self.room==TRAIN):return self.spy_target(key)
                return self.weapon_pickup if self.room==key else self.room_exit if self.room else indoor.ROOMS[key].approach
            if self.mansion_active:
                m=self.mansion
                if m.completed:return self.spy_target(self.invasion.destination) if self.invasion.destination else None
                if m.stage==0:return self.spy_target(AGENCY)
                if self.room in FLOORS:
                    f=FLOORS.index(self.room)
                    if m.guards:return min(m.guards,key=lambda e:math.dist(e.pos,(self.x,self.y))).pos
                    return (14.5,4.5) if f==2 else STAIR
                return self.spy_target(FLOORS[0])
            if self.spy_active:
                return self.spy_target(self.spy_destination()) if not self.spy.completed else None
            if self.agency_active and not self.agency.completed:
                if self.room:return self.people[0].pos if self.room==AGENCY else self.room_exit
                return indoor.ROOMS[AGENCY].approach
            if self.room:return h.ghost.pos if h.ghost else self.people[0].pos if self.room==h.destination else self.room_exit
            return indoor.ROOMS[h.destination].approach if h.destination else None
        if self.hunt_active and self.hunt.destination:
            if self.room:
                if self.room!=self.hunt.destination:return self.room_exit
                if self.hunt.ghost:return self.hunt.ghost.pos
                return self.people[0].pos
            return indoor.ROOMS[self.hunt.destination].approach
        if self.courier_active and self.courier.destination:
            if self.room:return self.people[0].pos if self.room==self.courier.destination else self.room_exit
            return indoor.ROOMS[self.courier.destination].approach
        return self.room_exit if self.room else self.driving.target if self.completed else TARGETS[self.stage]

    def nearby_room(self):
        if self.room or self.driving.in_car or self.chase_driving:return None
        options=[(math.dist((self.x,self.y),r.approach),key) for key,r in indoor.ROOMS.items() if key not in (TRAIN,*FLOORS[1:]) and (key!=FLOORS[0] or self.mansion_active and self.mansion.stage>=1) and r.campus==self.driving.campus]
        if not options:return None
        dist,key=min(options)
        return key if dist<.95 else None

    @property
    def weapon_pickup(self):
        if not self.horror_active or self.room not in LOCATIONS:return None
        return pickup_position(self.room) if LOCATIONS[self.room] not in self.horror.arsenal.owned else None

    @property
    def weapon_destination(self):
        key=self.horror.weapon_route
        return key if key in LOCATIONS and LOCATIONS[key] not in self.horror.arsenal.owned else None

    def guide_weapon(self):
        if not self.horror_active:return False
        choices=[key for key,i in LOCATIONS.items() if i not in self.horror.arsenal.owned]
        if not choices:self.horror.weapon_route=None;self.horror.event='All weapons unlocked';return False
        current=self.weapon_destination
        self.horror.weapon_route=choices[choices.index(current)+1] if current in choices and choices.index(current)+1<len(choices) else None if current in choices else choices[0]
        self.horror.event='Weapon route: '+indoor.ROOMS[self.weapon_destination].name if self.weapon_destination else 'Mission route resumed'
        return True

    def select_weapon(self,index):
        if not self.horror_active:return False
        if not isinstance(index,int) or not 0<=index<len(WEAPONS):return False
        if self.horror.arsenal.select(index):
            self.horror.weapon_route=None
            self.horror.event='Equipped '+self.horror.arsenal.weapon.name;return True
        self.horror.weapon_route=next((key for key,i in LOCATIONS.items() if i==index),None)
        self.horror.event='Follow arrow: '+WEAPONS[index].name
        return False

    def toggle_weapon_path(self):
        if not self.horror_active:return False
        h=self.horror;h.weapon_path_visible=not h.weapon_path_visible
        h.event='Weapon route line ON' if h.weapon_path_visible else 'Weapon route line OFF - follow arrow'
        return True

    @property
    def interaction_hint(self):
        if self.room in FLOORS:
            if math.dist((self.x,self.y),self.room_exit)<1.35:return 'F - Return downstairs' if self.room!=FLOORS[0] else 'F - Exit estate'
            if self.mansion.guards:return 'T Punch / Y Kick / U Block'
            if self.room==FLOORS[2]:
                if self.mansion.completed:return 'Portal breached - follow gold arrow to exit'
                return 'F - Confront Dr. Voss' if self.can_confront_voss else 'Approach Dr. Voss - follow gold arrow'
            return 'F - Use stairs to next floor'
        if self.room==TRAIN:return f'Train arriving in {math.ceil(self.spy.remaining)} seconds'
        if self.spy_active and self.room==LAB and self.spy.stage in (3,7) and math.dist((self.x,self.y),CONSOLE if self.spy.stage==3 else CORE)<1.15:return 'F - Calibrate console' if self.spy.stage==3 else 'F - Inspect reactor data'
        if self.spy_active and self.room==DEPOT and self.spy.stage==4 and math.dist((self.x,self.y),PARCEL)<1.15:return 'F - Take sealed mission parcel'
        if self.chase_active and not self.room:
            c=self.spy.pursuit
            if c.in_car:return 'F - Exit car after stopping' if c.cleared else 'WASD drive / Space brake / R retry'
            if self.in_ridgeview and math.dist((self.x,self.y),c.car.pos)<2.2:return 'F - Enter marked getaway car'
        if self.room:
            if self.invasion_active and not self.invasion.diamond and self.room==DIAMOND_ROOM and math.dist((self.x,self.y),DIAMOND_POS)<=1.2:return "F - Collect Protection Diamond"
            if self.weapon_pickup and math.dist((self.x,self.y),self.weapon_pickup)<=1.2:return 'F - Collect energy weapon'
            if math.dist((self.x,self.y),self.room_exit)<1.35:return 'F - Return outside'
            person=self.nearby_person()
            if person and self.invasion_active and self.room in ALLIES and person is self.people[0]:return "F - Meet "+person.role if self.invasion.diamond else "F - Ask about the Protection Diamond"
            if person and self.mansion_active and self.room==AGENCY and person is self.people[0]:return 'F - Receive Level 008 assignment' if self.mansion.stage==0 else 'R - Replay Level 007' if self.mansion.stage<=1 else 'Chief - Level 008 assigned'
            if person and self.spy_active and self.room in (HOME,AWAY) and person is self.people[0]:return "F - Board intercity train"
            if person and self.agency_active and not self.agency.completed and self.room==AGENCY and person is self.people[0]:return 'F - Meet the Chief'
            if person and self.horror_active and self.room==HOSPITAL and person is self.people[0]:return 'F - Receive hospital treatment'
            if person and self.horror_active and self.room==CENTRE and self.horror.destination==CENTRE and person is self.people[0]:return 'F - Secure Nightfall cylinders'
            if self.hunt_active and self.active_hunt.ghost:return 'G - Seal weakened ghost' if self.active_hunt.ghost.weak else 'T - Fire ecto blaster'
            if person and self.hunt_active and self.room==CENTRE and self.hunt.destination==CENTRE and person is self.people[0]:return 'F - Return cylinders' if self.hunt.joined else 'F - Join and collect equipment'
            if person and self.courier_active and self.room==self.courier.destination and person is self.people[0]:
                return 'F - Collect parcel' if self.courier.collected<3 else 'F - Hand over parcel' if self.courier.delivered<3 else 'F - Finish courier shift'
            return 'F - Talk to '+person.role if person else 'Explore the room / green EXIT'
        key=self.nearby_room()
        if key:return 'F - Enter '+indoor.ROOMS[key].name
        if not self.driving.campus and math.dist((self.x,self.y),indoor.APARTMENT_RESIDENT)<1.4:return 'F - Talk to resident'
        return ''

    def nearby_person(self):
        if self.people and self.horror_active and self.room in (HOSPITAL,CENTRE,AGENCY,HOME,AWAY,LAB) and math.dist((self.x,self.y),self.people[0].pos)<1.45:return self.people[0]
        if self.people and self.hunt_active and self.room==CENTRE and self.hunt.destination==CENTRE and math.dist((self.x,self.y),self.people[0].pos)<1.45:return self.people[0]
        if self.people and self.courier_active and self.room==self.courier.destination and math.dist((self.x,self.y),self.people[0].pos)<1.45:return self.people[0]
        people=sorted(self.people,key=lambda p:math.dist((self.x,self.y),p.pos))
        return people[0] if people and math.dist((self.x,self.y),people[0].pos)<1.45 else None

    def enter_room(self,key):
        if key in FLOORS:
            if not self.mansion_active or self.mansion.stage<1 or FLOORS.index(key)>max(0,self.mansion.stage-2):return False
            if key==FLOORS[0] and self.mansion.stage==1:self.mansion.stage=2
        self.invasion.flash=0.;self.invasion.beam=None
        self.room=key;self.return_pos=indoor.ROOMS[key].approach;self.people=indoor.population(indoor.ROOMS[key]);self.x,self.y=indoor.ROOMS[key].spawn;self.facing=-math.pi/2;self.moving=False
        self.dialogue_until=0.;self.interaction_message='Entered '+indoor.ROOMS[key].name
        if self.agency_active and key==AGENCY and self.agency.enter():self.interaction_message='Headquarters reached. Meet the Chief.'
        if self.hunt_active:self.active_hunt.spawn(key,(self.x,self.y),[p.pos for p in self.people])
        if key in FLOORS:self.setup_mansion_room()
        else:self.mansion.guards=[]
        if self.invasion_active:self.invasion.setup_people(key,self.people)
        return True

    def leave_room(self):
        if self.room in FLOORS[1:]:
            f=FLOORS.index(self.room);self.enter_room(FLOORS[f-1]);self.x,self.y=STAIR;return True
        room=indoor.ROOMS[self.room];x,y=room.approach
        others=[(a.x,a.y) for a in self.agents]+[e.pos for e in self.invasion.encounter(away(x,y)) if self.invasion_active and not room.campus]
        check=self.campus_clear if room.campus else lambda a,b:clear_position(a,b,others,self.traffic if self.courier_active else ())
        candidates=[(x,y)]+[(x+rad*math.cos(i*math.pi/8),y+rad*math.sin(i*math.pi/8)) for rad in (.4,.8,1.2,1.6) for i in range(16)]
        for a,b in candidates:
            if check(a,b):
                self.x,self.y=a,b;self.facing=room.facing;self.room=None;self.people=[];self.return_pos=None;self.moving=False;self.dialogue_until=0.;self.interaction_message='Returned outside';self.active_hunt.ghost=None;self.active_hunt.flash=0.;self.horror.blood=[];self.horror.clear_wave();self.mansion.guards=[];return True
        self.interaction_message='Door blocked. Try again.';return False

    def indoor_step(self,dt,keys,vector):
        room=indoor.ROOMS[self.room];self.elapsed+=dt
        if self.room in FLOORS:
            self.mansion.respawn_notice=max(0.,self.mansion.respawn_notice-dt)
            if self.mansion.respawn_grace>0:
                self.mansion.respawn_grace=max(0.,self.mansion.respawn_grace-dt)
                self.moving=False
                return False
        dx=int(bool({'d','right'}&keys))-int(bool({'a','left'}&keys));dy=int(bool({'s','down'}&keys))-int(bool({'w','up'}&keys))
        if vector is not None:dx,dy=vector
        old=(self.x,self.y)
        if dx or dy:
            self.facing=math.atan2(dy,dx);norm=math.hypot(dx,dy);speed=4.7 if self.horror_active and {'shift_l','shift_r'} & keys else 3.2
            nx=self.x+dx/norm*speed*dt;ny=self.y+dy/norm*speed*dt;others=[p.pos for p in self.people]+[e.pos for e in self.horror.enemies] if self.horror_active else [p.pos for p in self.people]+([self.active_hunt.ghost.pos] if self.active_hunt.ghost else [])
            others += [e.pos for e in self.mansion.guards]
            if self.room==FLOORS[2] and self.mansion.completed:others += list(CREATURES)
            if indoor.clear(room,nx,self.y,others):self.x=nx
            if indoor.clear(room,self.x,ny,others):self.y=ny
        self.moving=math.dist(old,(self.x,self.y))>1e-6
        if self.room in FLOORS:
            damage,changed=self.mansion.step(self.room,dt,(self.x,self.y),[p.pos for p in self.people],self.horror.arsenal,keys)
            if damage:
                self.health=max(0,self.health-damage);self.horror.record_hit((self.x,self.y));self.horror.event="Guard hit - block with U."
            if self.mansion.event:self.horror.event=self.mansion.event;self.mansion.event=""
            if self.health==0:
                # Respawn on this floor, retaining all recorded guard defeats.
                self.x,self.y=room.spawn;self.health=100;self.facing=-math.pi/2;self.moving=False
                self.setup_mansion_room();self.mansion.respawn_grace=1.25;self.mansion.respawn_notice=4.
                self.horror.hospital_requested=False;self.horror.injured=False;self.horror.blood=[];self.horror.damage_flash=0.
                self.horror.event="Respawned at floor checkpoint. Health restored."
                self.interaction_message="";self.dialogue_until=0.
                return True
            return changed
        h=self.active_hunt
        enemies=h.enemies if self.horror_active else [h.ghost] if h.ghost else []
        for p in self.people:
            others=[(self.x,self.y)]+[q.pos for q in self.people if q is not p]+[e.pos for e in enemies]
            threats=[e for e in enemies if not e.weak]
            if self.hunt_active and threats:
                flee(p,room,dt,min(threats,key=lambda e:math.dist(p.pos,e.pos)),others)
            else:
                if getattr(p,'panicked',False):p.route=[];p.panicked=False
                p.update(room,dt,self.rng,others)
        h.cooldown=max(0,h.cooldown-dt);h.flash=max(0,h.flash-dt)
        if self.hunt_active and h.ghost:
            if 't' in keys:h.fire(self.room,(self.x,self.y))
            damage=0
            for e in enemies:
                damage+=e.update(room,dt,(self.x,self.y),[p.pos for p in self.people]+[q.pos for q in enemies if q is not e],self.rng)
            self.health=max(0,self.health-damage)
            if damage and self.horror_active:h.record_hit((self.x,self.y));h.event='Injured - J for hospital guidance.'
            if self.horror_active and self.health==0:
                self.health=15;h.hospital_requested=True;self.enter_room(HOSPITAL);h.event='Emergency transfer. Speak to the doctor.';return True
            if self.health==0:
                self.health=100;self.people=indoor.population(room);self.x,self.y=room.spawn;self.moving=False
                h.spawn(self.room,(self.x,self.y),[p.pos for p in self.people]);h.event='Recovery: encounter restarted. Try again.'
                return True
        return False

    def capture_ghost(self):
        if not self.hunt_active or not self.room:return False
        previous=self.active_hunt.captured
        if not self.active_hunt.capture(self.room,(self.x,self.y)):return False
        reward=HORROR_REWARD if self.horror_active else HUNT_REWARD
        if self.active_hunt.captured>previous:self.credits+=reward[0];self.xp+=reward[1]
        return True

    def campus_clear(self,x,y):
        a,b,c,d=CAMPUS;r=RADIUS;v=self.driving
        return a+r<x<c-r and b+r<y<d-r and math.dist((x,y),INSTRUCTOR)>=2*r and all(math.dist((x,y),p)>=r+.16 for p in CONES) and not car_hits(v.x,v.y,v.heading,(x,y),r)

    @property
    def can_confront_voss(self):
        if self.room!=FLOORS[2] or self.mansion.stage!=4 or self.mansion.guards:
            return False
        pos=(self.x,self.y)
        return math.dist(pos,PORTAL)<1.5 or any(p.role=='Dr. Voss' and math.dist(pos,p.pos)<1.8 for p in self.people)

    def interact(self):
        self.interaction_message=''
        if self.room==TRAIN:return False
        if self.room in FLOORS:
            m=self.mansion;f=FLOORS.index(self.room);pos=(self.x,self.y)
            if math.dist(pos,self.room_exit)<1.35:return self.leave_room()
            if m.guards:
                self.interaction_message='Defeat the remaining guards first.';self.dialogue_until=self.elapsed+4;return False
            if f<2 and math.dist(pos,STAIR)<1.35:
                if m.stage==f+2:m.stage+=1
                return self.enter_room(FLOORS[f+1])
            if self.can_confront_voss:
                for person in self.people:
                    if person.role=="Dr. Voss":person.facing=math.atan2(self.y-person.y,self.x-person.x)
                m.stage=5;m.flash=0.;m.beam=None;m.attack_flash=0.;m.portal_started=self.elapsed;self.credits+=ESTATE_REWARD[0];self.xp+=ESTATE_REWARD[1]
                self.interaction_message='Voss: Too late, Agent! I have opened the portal. The creatures are here!';self.dialogue_until=self.elapsed+14;return True
            if f==2:
                self.interaction_message='Portal already opened. Level 009 unlocked.' if m.completed else 'Move closer to Dr. Voss and press F.'
                self.dialogue_until=self.elapsed+5
            return False
        if self.spy_active and self.room==LAB and self.spy.stage in (3,7):
            if math.dist((self.x,self.y),CONSOLE if self.spy.stage==3 else CORE)<1.15:
                before=self.spy.stage;self.spy.advance(before)
                self.interaction_message='Voss: Retrieve the sealed parcel from Helix Research Lab. Take the marked compact car afterward.' if before==3 else 'Evidence secured: Voss is creating an artificial spectral portal. Report to the Chief.'
                self.dialogue_until=self.elapsed+12;return True
        if self.spy_active and self.room==DEPOT and self.spy.stage==4 and math.dist((self.x,self.y),PARCEL)<1.15:
            self.spy.advance(4);self.interaction_message='Parcel acquired! Alarm triggered. Leave the lab and enter the marked car.';self.dialogue_until=self.elapsed+8;return True
        if self.chase_active and not self.room:
            c=self.spy.pursuit
            if c.in_car:
                if c.cleared and abs(c.speed)<.3:
                    for side in (1,-1):
                        x=c.car.x-math.sin(c.car.heading)*1.4*side;y=c.car.y+math.cos(c.car.heading)*1.4*side
                        if clear_position(x,y,[(a.x,a.y) for a in self.agents]):
                            c.in_car=False;self.x,self.y=x,y;self.spy.advance(5);self.interaction_message='Police pursuit cleared. Return the sealed parcel to Voss.';self.dialogue_until=self.elapsed+8;return True
                return False
            if self.in_ridgeview and math.dist((self.x,self.y),c.car.pos)<2.2:
                c.start();self.x,self.y=c.car.pos;self.facing=c.car.heading;self.interaction_message=c.event;self.dialogue_until=self.elapsed+5;return True
        if self.room:
            if self.invasion_active and self.invasion.collect(self.room,(self.x,self.y)):
                self.interaction_message="Protection Diamond acquired! Creatures will retreat. Find the Sorcerer Supreme.";self.dialogue_until=self.elapsed+9;return True
            if self.weapon_pickup and self.horror.arsenal.pickup(self.room,(self.x,self.y)):
                self.horror.weapon_route=None if self.horror.weapon_route==self.room else self.horror.weapon_route;self.interaction_message=f'Unlocked {WEAPONS[LOCATIONS[self.room]].name}. Press {LOCATIONS[self.room]+1} or K to equip.';self.horror.event=self.interaction_message;return True
            if math.dist((self.x,self.y),self.room_exit)<1.35:return self.leave_room()
            person=self.nearby_person()
            if person:
                if self.invasion_active and self.room in ALLIES and person is self.people[0]:
                    if not self.invasion.diamond:
                        self.interaction_message=person.role+": Find the Protection Diamond at Ridgeview Archive first.";self.dialogue_until=self.elapsed+8;return True
                    first=self.invasion.meet(self.room)
                    if self.room==HEALER:
                        self.health=100;self.horror.injured=False;self.horror.hospital_requested=False;self.horror.damage_flash=0.;self.horror.blood=[]
                    if first and self.invasion.completed:self.credits+=INVASION_REWARD[0];self.xp+=INVASION_REWARD[1]
                    self.interaction_message=person.role+": "+person.dialogue;self.dialogue_until=self.elapsed+10;return True
                if self.spy_active and person is self.people[0]:
                    if self.room in (HOME,AWAY) and self.spy.stage>=1:return self.board_train(self.room)
                    if self.room==LAB and self.spy.advance(6):
                        self.interaction_message='Voss: The component is finally here. Inspect my reactor now.';self.dialogue_until=self.elapsed+10;return True
                    if self.room==LAB and self.spy.advance(2):
                        self.interaction_message='Voss: You are hired. Calibrate the console. I have a special assignment for you.';self.dialogue_until=self.elapsed+12;return True
                    if self.room==AGENCY:
                        if self.spy.advance(0):self.interaction_message='Chief: Take the train to Ridgeview. Join Dr. Voss undercover and report his research.';self.dialogue_until=self.elapsed+12;return True
                        if self.spy.advance(8):
                            if not self.spy.rewarded:self.credits+=SPY_REWARD[0];self.xp+=SPY_REWARD[1];self.spy.rewarded=True
                            self.interaction_message='Chief: Spectral portal report received. Excellent work, Agent.';self.dialogue_until=self.elapsed+12;return True
                if self.mansion_active and self.room==AGENCY and person is self.people[0] and self.mansion.stage==0:
                    self.mansion.stage=1;self.interaction_message='Chief: Stop Voss at his three-storey estate in Ridgeview. Prevent the portal activation.';self.dialogue_until=self.elapsed+14;return True
                if self.agency_active and self.room==AGENCY and person is self.people[0]:
                    if self.agency.meet():
                        self.credits+=AGENCY_REWARD[0];self.xp+=AGENCY_REWARD[1]
                        self.interaction_message=BRIEFING;self.dialogue_until=self.elapsed+10;return True
                    if self.agency.completed:
                        self.interaction_message='Chief: '+(self.invasion.instruction+'.' if self.invasion_active and not self.invasion.completed else 'Both allies recruited. Level 010 unlocked.' if self.invasion_active else 'Follow the current mission in your journal.');self.dialogue_until=self.elapsed+6;return True
                if self.horror_active and person is self.people[0]:
                    if self.room==HOSPITAL and self.health<100:
                        self.health=100;self.horror.injured=False;self.horror.hospital_requested=False;self.horror.blood=[];self.horror.damage_flash=0.;self.interaction_message='Doctor: Treatment complete. Health restored.';self.dialogue_until=self.elapsed+6;self.horror.event='Hospital treatment complete: 100 HP';return True
                    if self.room==CENTRE and self.horror.destination==CENTRE:
                        self.horror.deposited=True;self.interaction_message='MISSION PASSED: Nightfall contained!';self.dialogue_until=self.elapsed+6;self.horror.event=APPOINTMENT;return True
                if self.hunt_active and self.room==CENTRE and self.hunt.destination==CENTRE and person is self.people[0]:
                    result=self.hunt.train()
                    if result:
                        self.health=100;self.interaction_message=result;self.dialogue_until=self.elapsed+6;return True
                if self.courier_active:
                    result=self.courier.interact(self.room,person is self.people[0])
                    if result:
                        if self.courier.completed:self.credits+=REWARD[0];self.xp+=REWARD[1]
                        self.interaction_message=result;self.dialogue_until=self.elapsed+6;return True
                self.interaction_message=person.role+': '+person.dialogue;self.dialogue_until=self.elapsed+6;return True
            return False
        key=self.nearby_room()
        if key:return self.enter_room(key)
        if not self.driving.campus and math.dist((self.x,self.y),indoor.APARTMENT_RESIDENT)<1.4:
            self.interaction_message='Resident: Welcome to the neighbourhood!';self.dialogue_until=self.elapsed+6;return True
        if not self.completed:return False
        v=self.driving
        if not v.campus and math.dist((self.x,self.y),SCHOOL)<1.25:
            v.campus=True;self.x,self.y=ENTRY
            for car in self.traffic:car.active=False
            if v.stage==0:v.stage=1
            return True
        if v.campus and v.stage==1 and math.dist((self.x,self.y),(v.x,v.y))<2.05:
            v.in_car=True;v.stage=2;self.x,self.y=v.x,v.y;return True
        if v.campus and v.stage==4:
            if v.in_car:
                for side in (1,-1):
                    x=v.x-math.sin(v.heading)*1.15*side;y=v.y+math.cos(v.heading)*1.15*side
                    if self.campus_clear(x,y):self.x,self.y=x,y;v.in_car=False;return True
        if v.campus and not v.in_car and v.stage==4 and math.dist((self.x,self.y),EXIT)<1.4:
            others=[(a.x,a.y) for a in self.agents]
            candidates=[SCHOOL]+[(30.5+dx,9.5+dy) for dx,dy in ((0,-1),(0,1),(-1,0),(-1,-1),(-1,1),(0,-2),(0,2))]
            for x,y in candidates:
                if clear_position(x,y,others):
                    v.campus=False;self.x,self.y=x,y;self.facing=math.pi;return True
        return False

    def retry(self):
        if self.spy_active and self.spy.completed and self.mansion.stage<=1 and self.room==AGENCY and self.nearby_person() is self.people[0]:
            self.spy.stage=1;self.spy.rewarded=True;self.spy.pursuit=__import__("pursuit").Pursuit();self.interaction_message="Chief: Repeat the undercover assignment. Previously earned rewards remain saved.";self.dialogue_until=self.elapsed+8;return True
        if self.room:return False
        if self.chase_driving:
            self.spy.pursuit.reset();self.x,self.y=self.spy.pursuit.car.pos;self.facing=self.spy.pursuit.car.heading;return True
        if self.driving.reset():self.x,self.y=self.driving.x,self.driving.y;return True
        return False

    def update(self,dt,keys,vector=None):
        # Subdivide even when called directly, preventing tunneling on slow frames.
        dt=min(max(dt,0),.35)
        steps=max(1,math.ceil(dt/.025)); checkpoint=False
        for _ in range(steps):
            if self._step(dt/steps,keys,vector):checkpoint=True
        return checkpoint

    def _step(self,dt,keys,vector):
        self.horror.damage_flash=max(0.,self.horror.damage_flash-dt)
        if self.room==TRAIN:
            self.elapsed+=dt;self.moving=False;self.spy.remaining=max(0.,self.spy.remaining-dt)
            if self.spy.remaining<=1e-6:
                dest=self.spy.destination or HOME;self.spy.destination='';self.enter_room(dest)
                if dest==AWAY:self.spy.advance(1)
                self.interaction_message='Arrived at '+indoor.ROOMS[dest].name;self.dialogue_until=self.elapsed+6;return True
            return False
        if self.room:return self.indoor_step(dt,keys,vector)
        self.elapsed+=dt
        v=self.driving
        if self.chase_driving:
            c=self.spy.pursuit
            def clear(x,y,h):
                return all(walkable(x+math.cos(h)*off,y+math.sin(h)*off,.55) for off in (-.52,0,.52)) and not any(car_hits(x,y,h,(a.x,a.y),RADIUS) for a in self.agents)
            changed=c.step(dt,keys,clear);self.x,self.y=c.car.pos;self.facing=c.car.heading;self.moving=abs(c.speed)>.03
            for a in self.agents:
                a.update(dt,self.rng,[(self.x,self.y)]+[(b.x,b.y) for b in self.agents if b is not a],(c.car,) if c.cleared else (c.car,c.police))
            if c.event:self.interaction_message=c.event;self.dialogue_until=self.elapsed+4;c.event=''
            return changed
        if v.campus and v.in_car:
            before=v.stage;changed=v.step(dt,keys);self.x,self.y=v.x,v.y;self.facing=v.heading;self.moving=abs(v.speed)>.03
            if before!=4 and v.stage==4:self.credits+=CREDITS;self.xp+=XP;v.speed=0.
            return changed
        dx=int(bool({'d','right'} & keys))-int(bool({'a','left'} & keys))
        dy=int(bool({'s','down'} & keys))-int(bool({'w','up'} & keys))
        if vector is not None:dx,dy=vector
        old=(self.x,self.y)
        traffic=tuple(self.traffic if self.courier_active else ()) + ((self.spy.pursuit.car,) if self.chase_active and self.in_ridgeview else ())
        if dx or dy:
            self.facing=math.atan2(dy,dx)
            speed=5.0 if 'shift_l' in keys or 'shift_r' in keys else 3.2
            norm=math.hypot(dx,dy);nx=self.x+dx/norm*speed*dt;ny=self.y+dy/norm*speed*dt
            others=[(a.x,a.y) for a in self.agents]+[e.pos for e in self.street_creatures]
            if (self.campus_clear(nx,self.y) if v.campus else clear_position(nx,self.y,others,traffic)):self.x=nx
            if (self.campus_clear(self.x,ny) if v.campus else clear_position(self.x,ny,others,traffic)):self.y=ny
        self.moving=math.hypot(self.x-old[0],self.y-old[1])>1e-6
        for a in self.agents:
            a.update(dt,self.rng,[(self.x,self.y)]+[(b.x,b.y) for b in self.agents if b is not a]+[e.pos for e in self.street_creatures],traffic)
        if self.invasion_active and not v.campus and self.invasion.step(self,dt,keys,traffic):return True
        for car in self.traffic if self.courier_active else ():car.step(dt,[(self.x,self.y)]+[(a.x,a.y) for a in self.agents],RADIUS)
        if self.completed:return False
        tx,ty=TARGETS[self.stage]
        if math.hypot(self.x-tx,self.y-ty)<(.43 if self.stage==0 else .65):
            self.stage+=1
            if self.completed:self.credits+=CREDITS;self.xp+=XP
            return True
        return False
