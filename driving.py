"""Level 002: isolated driving-school simulation and instructor feedback."""
import math
SCHOOL=(30.5,9.5)
CAMPUS=(34,5,52,17)
ENTRY=(35.2,9.5)
EXIT=ENTRY
EXIT_GATE=(34.08,9.5)
START=(37.,9.5)
INSTRUCTOR=(35.5,7.2)
GATES=((40,9.5),(44,9.5),(47,10.0),(47,13.0),(43,13.0))
PARK=(39.,13.)
CONES=tuple([(x,7.7) for x in (38,40,42,44,46,48)]+[(x,11.25) for x in (39,41,43,44.5)]+[(49,y) for y in (9,11,13,15)]+[(x,15) for x in (39,41,43,45,47)]+[(x,11.65) for x in (40,42,44)])
HALF_LENGTH=1.08
HALF_WIDTH=.53

def clamp(x,a,b):return max(a,min(b,x))
def angle_diff(a,b):return (a-b+math.pi)%(2*math.pi)-math.pi

def car_hits(x,y,heading,point,r):
    dx,dy=point[0]-x,point[1]-y;c,s=math.cos(heading),math.sin(heading)
    u,v=dx*c+dy*s,-dx*s+dy*c
    return math.hypot(max(abs(u)-HALF_LENGTH,0),max(abs(v)-HALF_WIDTH,0))<r

def car_clear(x,y,h):
    c,s=math.cos(h),math.sin(h);a,b,d,e=CAMPUS
    for u in (-HALF_LENGTH,HALF_LENGTH):
        for v in (-HALF_WIDTH,HALF_WIDTH):
            xx,yy=x+u*c-v*s,y+u*s+v*c
            if not (a+.15<xx<d-.15 and b+.15<yy<e-.15):return False
    return not any(car_hits(x,y,h,p,r) for p,r in [(p,.16) for p in CONES]+[(INSTRUCTOR,.45)])

class Driving:
    def __init__(self):
        self.stage=0 # 0 visit, 1 board, 2 course, 3 park, 4 passed
        self.campus=False;self.in_car=False;self.reset_car()
    def reset_car(self):
        self.x,self.y=START;self.heading=0.;self.speed=0.;self.damage=0;self.gate=0
        self.park_time=0.;self.contact=False
    def reset(self):
        if self.stage in (2,3):self.reset_car();self.stage=2;return True
        return False
    @property
    def target(self):
        if not self.campus and self.stage<4:return SCHOOL
        if self.stage==4 and self.campus and not self.in_car:return EXIT
        if self.stage==0:return SCHOOL
        if self.stage==1:return (self.x,self.y)
        if self.stage==2:return GATES[self.gate]
        if self.stage==3:return PARK
        return None
    @property
    def instruction(self):
        if not self.campus and self.stage<4:return 'Visit the driving school'
        if self.stage==4 and self.campus:return 'Exit training car (F)' if self.in_car else 'Follow the green EXIT marker'
        if self.stage==0:return 'Visit the driving school'
        if self.stage==1:return 'Approach the compact car'
        if self.stage==2:return f'Drive through gate {self.gate+1}/{len(GATES)}'
        if self.stage==3:return 'Park in the marked bay'
        return 'Driving licence earned'
    @property
    def advice(self):
        if not self.campus and self.stage<4:return 'At school entrance: F to enter'
        if self.stage==1:return 'Near driver door: F to enter car'
        if self.stage==4:return ('F to exit car' if self.in_car else 'Green EXIT gate - press F to leave' if self.campus else 'Licence earned. Free roam.')
        if self.damage:return 'Damage detected. R to retry test.'
        if self.stage==3:
            if math.dist((self.x,self.y),PARK)>.34:return 'Align inside bay, facing west'
            if abs(angle_diff(self.heading,math.pi))>math.radians(15):return 'Straighten car: face west'
            return 'Hold Space to stop and park'
        if abs(self.speed)>2.6:return 'Ease off throttle near cones'
        return 'Follow gold rings; avoid cones'
    def snapshot(self):
        return dict(stage=self.stage,campus=self.campus,in_car=self.in_car,x=self.x,y=self.y,heading=self.heading,damage=self.damage,gate=self.gate)
    def restore(self,d):
        self.stage=max(0,min(4,int(d.get('stage',0))))
        self.campus=bool(d.get('campus',False)) and self.stage>0
        self.in_car=bool(d.get('in_car',False)) and self.campus and self.stage>=2
        self.x,self.y=float(d.get('x',START[0])),float(d.get('y',START[1]));self.heading=float(d.get('heading',0))
        self.damage=max(0,min(100,int(d.get('damage',0))));self.gate=max(0,min(len(GATES),int(d.get('gate',0))))
        if not all(math.isfinite(v) for v in (self.x,self.y,self.heading)) or not car_clear(self.x,self.y,self.heading):
            self.reset_car()
            if self.stage in (2,3):self.stage=2
        if self.stage==2 and self.gate==len(GATES):self.stage=3
        if self.stage==3 and self.gate<len(GATES):self.stage=2
        if self.stage in (2,3):self.in_car=self.campus=True
    def step(self,dt,keys):
        if not self.in_car or self.stage not in (2,3):return False
        throttle=bool({'w','up'}&keys)-bool({'s','down'}&keys)
        steer=bool({'a','left'}&keys)-bool({'d','right'}&keys)
        brake='space' in keys
        if brake:self.speed*=max(0,1-8*dt)
        elif throttle:self.speed=clamp(self.speed+throttle*2.7*dt,-1.5,3.8)
        else:self.speed*=max(0,1-1.8*dt)
        if abs(self.speed)<.025:self.speed=0.
        h=self.heading+steer*self.speed*.95*dt
        nx=self.x+math.cos(h)*self.speed*dt;ny=self.y+math.sin(h)*self.speed*dt
        if car_clear(nx,ny,h):
            self.x,self.y,self.heading=nx,ny,h;self.contact=False
        else:
            if not self.contact:self.damage=min(100,self.damage+10)
            self.contact=True;self.speed=0.;self.park_time=0.
        if self.stage==2 and math.dist((self.x,self.y),GATES[self.gate])<.65:
            self.gate+=1
            if self.gate==len(GATES):self.stage=3
            return True
        if self.stage==3:
            ok=(self.damage==0 and math.dist((self.x,self.y),PARK)<.34 and abs(angle_diff(self.heading,math.pi))<math.radians(15) and abs(self.speed)<.08 and brake)
            self.park_time=self.park_time+dt if ok else 0.
            if self.park_time>=1.:self.stage=4;return True
        return False
