"""Level 005: adaptive fictional enemies, injuries and hospital recovery."""
from dataclasses import dataclass
import math
import interiors as indoor
from ghosthunt import Hunt, Ghost, sight, CENTRE
SITES=('cinema','school','library')
NAMES=('The Hollow','The Screaming Shade','The Crimson Revenant')
HP=(200,250,300)
WAVE_COUNTS=(2,3,4)
from combat import Arsenal
REWARD=(250,220)
HOSPITAL='hospital'
@dataclass
class HorrorGhost(Ghost):
    pressure:float=0.
    windup:float=0.
    recovery:float=0.
    dodge:float=0.
    dodge_side:int=1
    last_player:tuple=None
    memory:tuple=None
    attack_type:str="claw"
    attack_count:int=0
    def react(self):
        self.pressure=min(6.,self.pressure+1.25)
        if not self.weak and self.windup<=0 and self.recovery<=0 and self.pressure>=2.5:
            self.dodge=.42;self.dodge_side*=-1
    def update(self,room,dt,player,people,rng):
        self.pressure=max(0.,self.pressure-dt*.35);self.attack_wait=max(0.,self.attack_wait-dt)
        self.replan-=dt;dist=math.dist(self.pos,player);visible=sight(room,self.pos,player)
        prev=self.last_player or player;self.last_player=player
        if visible:self.memory=player
        if self.weak:self.state='WEAKENED';self.windup=0.;return 0
        if self.windup>0:
            self.state='SHOCKWAVE - RETREAT' if self.attack_type=='shockwave' else 'CLAW WINDUP - DODGE';self.windup=max(0.,self.windup-dt)
            if self.windup==0:
                self.recovery=.72;self.attack_wait=.95;self.attack_count+=1
                reach=3.35 if self.attack_type=="shockwave" else 2.35
                if dist<reach and visible:return (18+6*self.kind) if self.attack_type=="claw" else (21+6*self.kind)
            return 0
        if self.recovery>0:
            self.recovery=max(0.,self.recovery-dt);self.state='RECOVERING - FIRE NOW';return 0
        if self.dodge>0:
            self.dodge=max(0.,self.dodge-dt);self.state='EVADE';angle=math.atan2(player[1]-self.y,player[0]-self.x)+self.dodge_side*math.pi/2
            return self.move(room,dt,angle,3.5,player,people)
        if visible and self.attack_wait==0:
            if dist<1.75:
                self.attack_type='claw';self.windup=.58-.05*self.kind;self.state='CLAW WINDUP - DODGE';return 0
            if 1.75<=dist<3.15 and self.attack_count%3==2:
                self.attack_type='shockwave';self.windup=.78;self.state='SHOCKWAVE - RETREAT';return 0
        # Predict lateral movement, remember last sighting, and navigate when occluded.
        if visible and dist<7:
            self.state='HUNT';lead=min(.6,dist/5);vx=(player[0]-prev[0])/max(dt,.001);vy=(player[1]-prev[1])/max(dt,.001)
            goal=(player[0]+max(-1,min(1,vx*lead)),player[1]+max(-1,min(1,vy*lead)))
            if not indoor.clear(room,*goal):goal=player
        else:
            self.state='SEARCH' if self.memory else 'HAUNT'
            if self.replan<=0 or not self.route:
                cells=indoor.cells(room);target=self.memory or player
                if self.memory:cells.sort(key=lambda p:math.dist((p[0]+.5,p[1]+.5),target))
                else:rng.shuffle(cells)
                self.route=[]
                for cell in cells[:18]:
                    route=indoor.path(room,(int(self.x),int(self.y)),cell,())
                    if route:self.route=route;break
                self.replan=.55
            if not self.route:return 0
            goal=self.route[0]
            if math.dist(self.pos,goal)<.08:self.route.pop(0);return 0
        angle=math.atan2(goal[1]-self.y,goal[0]-self.x)
        return self.move(room,dt,angle,2.25+.35*self.kind,player,people,max_step=math.dist(self.pos,goal))
    def move(self,room,dt,angle,speed,player,people,max_step=99.):
        step=min(speed*dt,max_step)
        for off in (0,.55,-.55,1.1,-1.1,1.57,-1.57):
            x=self.x+math.cos(angle+off)*step;y=self.y+math.sin(angle+off)*step
            if indoor.clear(room,x,y,[player]+list(people)):self.x,self.y=x,y;break
        return 0

class Horror(Hunt):
    def __init__(self):
        super().__init__();self.joined=True;self.blood=[];self.injured=False;self.hospital_requested=False;self.arsenal=Arsenal();self.damage_flash=0.;self.shot_weapon=0;self.extras=[];self.wave_captured=0;self.weapon_route=None;self.weapon_path_visible=False
    @property
    def destination(self):return None if self.completed else CENTRE if self.captured==3 else SITES[self.captured]
    @property
    def instruction(self):return 'Nightfall contained' if self.completed else 'Secure cylinders at centre' if self.captured==3 else 'Hunt '+NAMES[self.captured]
    @property
    def progress(self):return (self.captured+int(self.deposited))/4
    @property
    def enemies(self):return ([self.ghost] if self.ghost else [])+self.extras
    def clear_wave(self):
        self.ghost=None;self.extras=[];self.wave_captured=0;self.flash=0.;self.beam_end=None
    def spawn(self,key,player,people):
        self.clear_wave()
        self.ghost=None;self.flash=0.;self.cooldown=0.;self.beam_end=None;self.blood=[]
        if key!=self.destination or self.captured>=3:return
        room=indoor.ROOMS[key];choices=[(x+.5,y+.5) for x,y in indoor.cells(room) if indoor.clear(room,x+.5,y+.5,[player]+list(people)) and (x,y) in indoor.reachable(room)]
        if room.width>indoor.WIDTH:
            distant=[p for p in choices if p[1]<room.depth*.70 and math.dist(p,player)>4.0]
            if len(distant)>=WAVE_COUNTS[self.captured]:choices=distant
        if choices:
            x,y=max(choices,key=lambda p:math.dist(p,player));hp=HP[self.captured];self.ghost=HorrorGhost(x,y,hp,hp,self.captured)
            for i in range(1,WAVE_COUNTS[self.captured]):
                available=[p for p in choices if math.dist(p,player)>2 and all(math.dist(p,e.pos)>=1.35 for e in self.enemies)]
                if not available:available=[p for p in choices if all(math.dist(p,e.pos)>=.85 for e in self.enemies)]
                if not available:raise RuntimeError('Not enough safe ghost spawn locations')
                x,y=max(available,key=lambda p:min(math.dist(p,e.pos) for e in self.enemies));hp=max(70,round(HP[self.captured]*.48));self.extras.append(HorrorGhost(x,y,hp,hp,self.captured,attack_wait=.8+i*.55))
    def fire(self,key,player):
        if self.cooldown>0:return False
        candidates=[e for e in self.enemies if not e.weak and sight(indoor.ROOMS[key],player,e.pos)]
        if candidates:
            target=min(candidates,key=lambda e:math.dist(player,e.pos))
            if target is not self.ghost:
                others=[e for e in self.enemies if e is not target];self.ghost=target;self.extras=others
        g=self.ghost
        if not g or g.weak:return False
        w=self.arsenal.weapon;self.shot_weapon=self.arsenal.selected
        self.cooldown=w.interval;self.flash=min(.17,w.interval*.75);self.beam_end=g.pos;self.shots+=1
        if math.dist(player,g.pos)<=w.reach and sight(indoor.ROOMS[key],player,g.pos):
            damage=max(1,round(w.damage*(1.30 if g.recovery>0 or g.windup>0 else .48 if g.dodge>0 else 1.)))
            g.hp=max(1,g.hp-damage);g.react();self.event='Ghost weakened! Press G nearby.' if g.weak else w.name+' hit!'
        else:
            # Show a short visible miss, ending before walls/furniture.
            angle=math.atan2(g.y-player[1],g.x-player[0]);end=player
            for j in range(1,int(w.reach/.10)+1):
                p=(player[0]+math.cos(angle)*j*.10,player[1]+math.sin(angle)*j*.10)
                if not indoor.clear(indoor.ROOMS[key],*p,r=.04):break
                end=p
            self.beam_end=end;self.event='Out of range or blocked.'
        return True
    def capture(self,key,player):
        candidates=[e for e in self.enemies if e.weak and math.dist(player,e.pos)<=1.9 and sight(indoor.ROOMS[key],player,e.pos)]
        if not candidates:self.event='Weaken a ghost and move closer to capture.';return False
        target=min(candidates,key=lambda e:math.dist(player,e.pos));remaining=[e for e in self.enemies if e is not target]
        self.wave_captured+=1;self.flash=0.;self.beam_end=None
        self.ghost=remaining[0] if remaining else None;self.extras=remaining[1:]
        if remaining:self.event=f'Ghost contained. {len(remaining)} remaining.'
        else:
            self.captured+=1;self.wave_captured=0;self.event=f'Site {self.captured}/3 cleared! +250 CR / +220 XP'
        return True
    def record_hit(self,player):
        self.damage_flash=.48;self.injured=True;self.blood=(self.blood+[player])[-18:]
    def snapshot(self):return dict(**super().snapshot(),injured=self.injured,hospital_requested=self.hospital_requested,arsenal=self.arsenal.snapshot(),weapon_route=self.weapon_route,weapon_path_visible=self.weapon_path_visible)
    def restore(self,d):
        super().restore(dict(d,joined=True));self.injured=bool(d.get('injured',False));self.hospital_requested=bool(d.get('hospital_requested',False));self.arsenal.restore(d.get('arsenal',{}));self.weapon_route=d.get('weapon_route') if isinstance(d.get('weapon_route'),str) else None;self.weapon_path_visible=d.get('weapon_path_visible') is True
