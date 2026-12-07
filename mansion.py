"""Level 008: hand-to-hand combat, three mansion floors and portal cliffhanger."""
from dataclasses import dataclass, field
import math
import interiors as indoor


FLOORS=('voss_mansion','voss_mansion_upper','voss_mansion_vault')
BOUNDS=(108,24,117,34)
NAME='Voss Estate'
REWARD=(250,220)
STAIR=(12.,1.6)
PORTAL=(12.,3.4)
# Three wide rooms, connected through stair landing interactions.
for i,key in enumerate(FLOORS):
    furniture=(('sofa',4,5,3,1.2),('sofa',20,5,3,1.2),('desk',4,12,3,1),('desk',20,12,3,1),('locker',3,17,2,.9),('locker',21,17,2,.9)) if i==0 else (('shelf',3,4,2.5,1),('shelf',21,4,2.5,1),('desk',5,10,3,1.2),('desk',19,10,3,1.2),('sofa',4,16,3,1),('sofa',20,16,3,1)) if i==1 else (('operations',4,4,3,1.3),('operations',20,4,3,1.3),('reactor',12,1.2,2.8,1.3),('containment',4,13,3,1.2),('containment',20,13,3,1.2),('locker',4,18,2,.9),('locker',20,18,2,.9))
    if i<2:furniture+= (('stairsolid',12,.55,2.4,.72),)
    indoor.ROOMS[key]=indoor.Room(('Voss Estate - Ground Floor','Voss Estate - First Floor','Voss Estate - Second Floor')[i],(112.5,23.95),(112.5,23.15),-math.pi/2,'#a4a6ad',('#67534c','#44576d','#493b68')[i],furniture,('Estate security','Restricted area.'),False,24.,22.)

COUNTS=(2,3,4)
HP=(78,112,150)
SPEED=(1.6,2.,2.45)
DAMAGE=(7,10,14)
POSITIONS=(((9,8),(15,8)),((8,7),(16,7),(12,12)),((7,7),(17,7),(8,14),(16,14)))
CREATURES=((9,4.5),(15,4.5),(12,6.5))

@dataclass(frozen=True)
class Strike:
    damage:int
    reach:float
    interval:float
    windup:float

STRIKES={'punch':Strike(32,1.20,.36,.10),'kick':Strike(52,1.58,.64,.19)}


def visible(room,a,b):
    n=max(1,math.ceil(math.dist(a,b)*5))
    return all(indoor.clear(room,a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n,r=.05) for i in range(n+1))

@dataclass
class Guard:
    ident:int
    floor:int
    x:float
    y:float
    hp:int
    facing:float=math.pi/2
    moving:bool=False
    state:str='WATCH'
    cooldown:float=1.4
    windup:float=0.
    route:list=field(default_factory=list)
    replan:float=0.
    last_weapon:int=-1
    repeats:int=0
    attack_kind:str='punch'
    recovery:float=0.
    stagger:float=0.
    @property
    def pos(self):return self.x,self.y
    @property
    def max_hp(self):return HP[self.floor]
    def hit(self,weapon,index):
        self.repeats=self.repeats+1 if index==self.last_weapon else 1
        self.last_weapon=index
        # Higher-floor guards adapt to repeated moves; alternate punch and kick.
        resistance=min(.38 if self.floor==2 else .22,self.repeats*.05) if self.floor else 0.
        damage=max(1,round(weapon.damage*(1-resistance)));self.hp=max(0,self.hp-damage)
        self.stagger=.32
        return damage
    def step(self,room,dt,player,others):
        self.moving=False;self.cooldown=max(0.,self.cooldown-dt);self.replan-=dt
        distance=math.dist(self.pos,player);self.facing=math.atan2(player[1]-self.y,player[0]-self.x)
        sight=distance<5.2 and visible(room,self.pos,player)
        self.recovery=max(0.,self.recovery-dt)
        self.stagger=max(0.,self.stagger-dt)
        if self.stagger>0 and self.windup<=0:
            self.state='STAGGER';return 0
        if self.windup>0:
            self.windup-=dt;self.state='CHARGING'
            if self.windup<=0:
                self.cooldown=1.75-self.floor*.18;self.recovery=.25;self.state='RECOVER'
                reach=STRIKES[self.attack_kind].reach
                return (DAMAGE[self.floor]+(3 if self.attack_kind=='kick' else 0)) if sight and distance<=reach else 0
            return 0
        reach=STRIKES['kick'].reach if self.floor else STRIKES['punch'].reach
        if sight and distance<=reach:
            if not self.cooldown:
                self.attack_kind='kick' if self.floor and (distance>1.15 or self.attack_kind=='punch') else 'punch'
                self.windup=.58-self.floor*.08;self.state='CHARGING'
            else:self.state='RECOVER'
            return 0
        if distance>10 and self.hp==self.max_hp:self.state='WATCH';return 0
        self.state='PURSUE'
        if self.replan<=0 or not self.route:
            blocked={(int(x),int(y)) for x,y in others if (x,y)!=player}
            self.route=indoor.path(room,(int(self.x),int(self.y)),(int(player[0]),int(player[1])),blocked);self.replan=.55
        goal=player if sight else self.route[0] if self.route else player
        if self.route and math.dist(self.pos,self.route[0])<.14:self.route.pop(0)
        angle=math.atan2(goal[1]-self.y,goal[0]-self.x)
        for turn in (0,.5,-.5,1.,-1.):
            a=angle+turn;nx=self.x+math.cos(a)*SPEED[self.floor]*dt;ny=self.y+math.sin(a)*SPEED[self.floor]*dt
            if indoor.clear(room,nx,ny,others):self.x,self.y=nx,ny;self.facing=a;self.moving=True;break
        return 0

class Mansion:
    def __init__(self):
        self.stage=0;self.defeated=[set(),set(),set()];self.guards=[];self.cooldown=0.;self.flash=0.;self.beam=None;self.shot_weapon=0;self.shots=0;self.event='';self.attack_flash=0.;self.attack_origin=None;self.action=None;self.action_time=0.;self.pending=False;self.aim=None;self.blocking=False;self.last_hit=False;self.respawn_grace=0.;self.respawn_notice=0.;self.block_weight=0.
    @property
    def completed(self):return self.stage==5
    @property
    def progress(self):return self.stage/5
    @property
    def instruction(self):return ('Meet the Chief for the new assignment','Travel to Voss Estate in Ridgeview','Clear ground floor and use stairs','Clear first floor and use stairs','Clear second floor and confront Voss','PORTAL OPEN - Level 009 unlocked')[self.stage]
    def spawn(self,key):
        self.guards=[];self.flash=0.;self.beam=None;self.cooldown=0.;self.attack_flash=0.;self.attack_origin=None;self.action=None;self.action_time=0.;self.pending=False;self.aim=None;self.blocking=False;self.last_hit=False;self.respawn_grace=0.;self.respawn_notice=0.;self.block_weight=0.
        if key not in FLOORS or self.stage<2 or self.completed:return
        f=FLOORS.index(key)
        if f!=self.stage-2:return
        self.guards=[Guard(i,f,*p,HP[f]) for i,p in enumerate(POSITIONS[f]) if i not in self.defeated[f]]
    def strike(self,key,player,kind):
        if self.cooldown>0 or not self.guards:return False
        w=STRIKES[kind];self.cooldown=w.interval;self.action=kind;self.action_time=w.interval;self.pending=True;self.last_hit=False
        target=min(self.guards,key=lambda e:math.dist(e.pos,player));self.aim=target.pos
        self.shots+=1
        return True
    def resolve_strike(self,key,player):
        self.pending=False;w=STRIKES[self.action];room=indoor.ROOMS[key]
        choices=[e for e in self.guards if math.dist(e.pos,player)<=w.reach and visible(room,player,e.pos)]
        if not choices:return
        e=min(choices,key=lambda q:math.dist(q.pos,player));self.aim=e.pos;self.flash=.15;self.beam=e.pos;self.last_hit=True
        e.hit(w,0 if self.action=='punch' else 1)
        if e.hp==0:
            self.defeated[e.floor].add(e.ident);self.guards.remove(e);self.event=f'Guard defeated - {len(self.guards)} remaining' if self.guards else 'Floor cleared - follow the gold marker.'
    def step(self,key,dt,player,people,arsenal,keys):
        self.cooldown=max(0.,self.cooldown-dt);self.flash=max(0.,self.flash-dt);self.attack_flash=max(0.,self.attack_flash-dt)
        self.action_time=max(0.,self.action_time-dt)
        before=len(self.guards)
        if self.pending and self.action_time<=STRIKES[self.action].interval-STRIKES[self.action].windup:
            self.resolve_strike(key,player)
        self.blocking='u' in keys and self.action_time<=0
        self.block_weight=max(0.,min(1.,self.block_weight+dt*(9 if self.blocking else -9)))
        if not self.blocking and self.cooldown<=0:
            if 'y' in keys:self.strike(key,player,'kick')
            elif 't' in keys:self.strike(key,player,'punch')
        damage=0
        for guard in self.guards:
            hit=guard.step(indoor.ROOMS[key],dt,player,[player]+people+[q.pos for q in self.guards if q is not guard])
            if hit:
                self.attack_origin=guard.pos
                hit=max(1,round(hit*.25)) if self.blocking else hit
            damage+=hit
        if damage:self.attack_flash=.22
        return damage,before!=len(self.guards)
    def snapshot(self):return {'stage':self.stage,'defeated':[sorted(s) for s in self.defeated]}
    def restore(self,data):
        if not isinstance(data,dict):return
        try:self.stage=max(0,min(5,int(data.get('stage',0))))
        except (ValueError,TypeError):return
        raw=data.get('defeated',[])
        for i in range(3):
            if i<self.stage-2:self.defeated[i]=set(range(COUNTS[i]))
            elif isinstance(raw,list) and i<len(raw) and isinstance(raw[i],list):self.defeated[i]={j for j in raw[i] if isinstance(j,int) and 0<=j<COUNTS[i]}
