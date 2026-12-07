"""Fictional arcade pursuit: checkpoint challenge, not real-world driving tactics."""
from dataclasses import dataclass, field
import math
from driving import car_hits, clamp, angle_diff

DEPOT='ridge_research'
PARCEL=(7.6,4.2)
# Extended fictional arcade route, east research district to Voss.
RIDGE_BOUNDS=(72,0,184,36)
ROUTE_REVISION=2
START=(174.,11.8)
POLICE_START=(174.,9.1)
GATES=((174.,16.),(170.,20.),(164.,22.),(156.,22.),(148.,22.),(140.,22.),(132.,20.),(124.,17.),(116.,14.),(108.,11.),(101.,11.))
COURSE_LENGTH=sum(math.dist(a,b) for a,b in zip((START,)+GATES,GATES))

@dataclass
class Vehicle:
    x:float
    y:float
    heading:float=math.pi/2
    def hits(self,x,y,r):return car_hits(self.x,self.y,self.heading,(x,y),r)
    @property
    def pos(self):return self.x,self.y

@dataclass
class Pursuit:
    car:Vehicle=field(default_factory=lambda:Vehicle(*START))
    police:Vehicle=field(default_factory=lambda:Vehicle(*POLICE_START))
    in_car:bool=False
    gate:int=0
    speed:float=0.
    damage:int=0
    pressure:float=0.
    contact:bool=False
    trail:list=field(default_factory=list)
    event:str=''
    attempts:int=0
    @property
    def cleared(self):return self.gate==len(GATES)
    @property
    def target(self):return self.car.pos if not self.in_car or self.cleared else GATES[self.gate]
    def start(self):
        self.in_car=True;self.trail=[self.car.pos];self.event='Police pursuit! Follow the gold driving checkpoints.'
    def reset(self):
        attempts=self.attempts+1;self.__dict__.update(Pursuit().__dict__);self.attempts=attempts;self.start();self.event='Pursuit restarted. Follow the marked course.'
    def snapshot(self):
        return dict(route_revision=ROUTE_REVISION,car=[*self.car.pos,self.car.heading],police=[*self.police.pos,self.police.heading],in_car=self.in_car,gate=self.gate,damage=self.damage,pressure=self.pressure,attempts=self.attempts,trail=self.trail[-200:])
    def restore(self,d):
        if not isinstance(d,dict):return
        # Old checkpoints belong to another course. Restart just this chase,
        # preserving whether the player was already in the car and attempts.
        if d.get('route_revision')!=ROUTE_REVISION:
            self.__dict__.update(Pursuit().__dict__)
            if d.get('in_car') is True:self.start()
            try:self.attempts=max(0,int(d.get('attempts',0)))
            except (TypeError,ValueError,OverflowError):pass
            return
        try:
            def vehicle(key):
                x,y,h=map(float,d[key]);assert RIDGE_BOUNDS[0]+1<x<RIDGE_BOUNDS[2]-1 and 1<y<35 and all(map(math.isfinite,(x,y,h)));return Vehicle(x,y,h)
            self.car=vehicle('car');self.police=vehicle('police');self.in_car=bool(d['in_car']);self.gate=int(clamp(int(d['gate']),0,len(GATES)));self.damage=int(clamp(int(d['damage']),0,100));self.pressure=clamp(float(d.get('pressure',0)),0,2.);self.attempts=max(0,int(d.get('attempts',0)))
            self.trail=[tuple(map(float,p)) for p in d.get('trail',[]) if len(p)==2 and RIDGE_BOUNDS[0]+1<float(p[0])<RIDGE_BOUNDS[2]-1 and 1<float(p[1])<35][-200:]
        except (TypeError,ValueError,KeyError,AssertionError,OverflowError):self.__dict__.update(Pursuit().__dict__)
    def step(self,dt,keys,clear):
        if not self.in_car:return False
        throttle=int(bool({'w','up'}&keys))-int(bool({'s','down'}&keys));steer=int(bool({'a','left'}&keys))-int(bool({'d','right'}&keys))
        if 'space' in keys:self.speed*=max(0,1-8*dt)
        elif throttle:self.speed=clamp(self.speed+throttle*3.8*dt,-1.8,4.6)
        else:self.speed*=max(0,1-2*dt)
        if abs(self.speed)<.025:self.speed=0.
        c=self.car;h=c.heading+steer*self.speed*.78*dt;x=c.x+math.cos(h)*self.speed*dt;y=c.y+math.sin(h)*self.speed*dt
        if clear(x,y,h) and (self.cleared or math.dist((x,y),self.police.pos)>2.25):c.x,c.y,c.heading=x,y,h;self.contact=False
        elif abs(self.speed)>.05:
            if not self.contact:self.damage=min(100,self.damage+12);self.event='Vehicle collision - damage increased.'
            self.contact=True;self.speed=0.
        if self.cleared:return False
        if not self.trail or math.dist(c.pos,self.trail[-1])>.32:self.trail.append(c.pos)
        # Arcade opponent follows the player's in-game movement trail.
        p=self.police
        if len(self.trail)>200:self.trail=self.trail[-200:]
        if self.trail:
            target=self.trail[0];dist=math.dist(p.pos,target)
            if dist<.12:self.trail.pop(0)
            else:
                h=math.atan2(target[1]-p.y,target[0]-p.x);step=min(dist,3.05*dt);nx=p.x+math.cos(h)*step;ny=p.y+math.sin(h)*step
                if math.dist((nx,ny),c.pos)>2.25 and clear(nx,ny,h):p.x,p.y,p.heading=nx,ny,h
        self.pressure=max(0,self.pressure+dt if math.dist(c.pos,p.pos)<2.85 else self.pressure-dt*1.5)
        if self.damage>=100 or self.pressure>=2.5:self.reset();return True
        if math.dist(c.pos,GATES[self.gate])<1.15:
            self.gate+=1;self.event='Pursuit cleared. Stop and press F to leave the car.' if self.cleared else f'Chase checkpoint {self.gate}/{len(GATES)} cleared.';return True
        return False
