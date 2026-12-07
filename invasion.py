"""Level 009: post-breach street creatures and two mystical allies."""
from dataclasses import dataclass
import math

SORCERER='ridge_gallery'
HEALER='community'
ALLIES={SORCERER:('Sorcerer Supreme','#7754ab','The breach links two worlds. I will help you seal it.'),HEALER:('Healer','#55ad91','I can restore your vitality. We must prepare for the next chapter.')}
DIAMOND_ROOM='ridge_archive'
DIAMOND_POS=(8.,6.4)
PROTECTION_RADIUS=5.0
REWARD=(250,220)
SPAWNS=((10.9,40),(21.3,50),(16,30.5),(101,23),(89,18),(123,19))

@dataclass
class Creature:
    ident:int
    x:float
    y:float
    hp:int=110
    facing:float=0.
    cooldown:float=0.
    windup:float=0.
    state:str='ROAM'
    @property
    def pos(self):return self.x,self.y

class Invasion:
    def __init__(self):
        self.diamond=False;self.met=set();self.repelled=set();self.creatures=[Creature(i,*p) for i,p in enumerate(SPAWNS)]
        self.cooldown=0.;self.flash=0.;self.beam=None;self.shots=0
    @property
    def completed(self):return self.diamond and len(self.met)==2
    @property
    def destination(self):return DIAMOND_ROOM if not self.diamond else next((k for k in ALLIES if k not in self.met),None)
    @property
    def instruction(self):return 'Find the Protection Diamond' if not self.diamond else 'Find the Sorcerer Supreme' if SORCERER not in self.met else 'Find the Healer' if HEALER not in self.met else 'Allies recruited - Level 010 unlocked'
    @property
    def progress(self):return (int(self.diamond)+len(self.met))/3
    def snapshot(self):return {'diamond':self.diamond,'met':sorted(self.met),'repelled':sorted(self.repelled)}
    def restore(self,d):
        self.met=set(d.get('met',[])) & ALLIES.keys();self.repelled={i for i in d.get('repelled',[]) if isinstance(i,int) and 0<=i<len(SPAWNS)}
        # Existing V29 ally progress is grandfathered; never revoke completed missions.
        self.diamond=d.get('diamond') is True or bool(self.met)
    def collect(self,room,pos):
        if self.diamond or room!=DIAMOND_ROOM or math.dist(pos,DIAMOND_POS)>1.2:return False
        self.diamond=True
        for e in self.creatures:e.windup=0.;e.state='REPELLED'
        return True
    def setup_people(self,room,people):
        if room in ALLIES and people:
            p=people[0];p.role,p.color,p.dialogue=ALLIES[room];p.stationary=True
    def encounter(self,ridge):return [e for e in self.creatures if e.ident not in self.repelled and (e.ident>=3)==ridge]
    def meet(self,room):
        if not self.diamond or room not in ALLIES or room in self.met:return False
        self.met.add(room);return True
    def step(self,g,dt,keys,traffic):
        from game import clear_position
        from navigation import segment_clear
        self.cooldown=max(0,self.cooldown-dt);self.flash=max(0,self.flash-dt)
        enemies=self.encounter(g.in_ridgeview);pos=(g.x,g.y);changed=False
        weapon=g.horror.arsenal.weapon
        if 't' in keys and self.cooldown<=0:
            targets=[e for e in enemies if math.dist(pos,e.pos)<=weapon.reach and segment_clear(None,pos,e.pos)]
            if targets:
                e=min(targets,key=lambda e:math.dist(pos,e.pos));self.cooldown=weapon.interval;self.flash=.15;self.beam=e.pos;self.shots+=1;e.hp=max(0,e.hp-weapon.damage)
                if not e.hp:self.repelled.add(e.ident);g.horror.event='Creature repelled. Continue to the allies.';changed=True
        enemies=self.encounter(g.in_ridgeview)
        for e in enemies:
            distance=math.dist(e.pos,pos);e.cooldown=max(0,e.cooldown-dt)
            if self.diamond:
                # Protection cancels even an already charged attack. Monsters remain visible.
                e.windup=0.;e.state='REPELLED' if distance<PROTECTION_RADIUS+2 else 'ROAM'
                if distance<PROTECTION_RADIUS+2:
                    angle=math.atan2(e.y-pos[1],e.x-pos[0]) if distance>1e-6 else e.facing
                    others=[pos]+[(a.x,a.y) for a in g.agents]+[q.pos for q in enemies if q is not e]
                    for turn in (0,.45,-.45,.9,-.9,1.3,-1.3):
                        a=angle+turn;x=e.x+math.cos(a)*4.1*dt;y=e.y+math.sin(a)*4.1*dt
                        if math.dist((x,y),pos)>distance and clear_position(x,y,others,traffic):e.x,e.y,e.facing=x,y,a;break
                else:
                    home=SPAWNS[e.ident];goal=(home[0]+1.6*math.cos(g.elapsed*.18+e.ident),home[1]+1.6*math.sin(g.elapsed*.18+e.ident))
                    a=math.atan2(goal[1]-e.y,goal[0]-e.x);x=e.x+math.cos(a)*.8*dt;y=e.y+math.sin(a)*.8*dt
                    others=[pos]+[(b.x,b.y) for b in g.agents]+[q.pos for q in enemies if q is not e]
                    if math.dist((x,y),pos)>=PROTECTION_RADIUS+1 and clear_position(x,y,others,traffic):e.x,e.y,e.facing=x,y,a
                continue
            if e.windup>0:
                e.windup=max(0,e.windup-dt);e.state='CHARGING'
                if e.windup==0:
                    e.cooldown=1.6;e.state='RECOVER'
                    if distance<1.65 and segment_clear(None,e.pos,pos):
                        g.health=max(0,g.health-12);g.horror.record_hit(pos);g.horror.event='Creature attack - J for hospital.'
                continue
            if distance<=1.35:
                if e.cooldown==0 and segment_clear(None,e.pos,pos):e.windup=.55;e.state='CHARGING'
                continue
            if distance<8:
                goal=pos;e.state='CHASE';speed=2.45
            else:
                home=SPAWNS[e.ident];goal=(home[0]+1.6*math.cos(g.elapsed*.18+e.ident),home[1]+1.6*math.sin(g.elapsed*.18+e.ident));e.state='ROAM';speed=.8
            angle=math.atan2(goal[1]-e.y,goal[0]-e.x)
            others=[pos]+[(a.x,a.y) for a in g.agents]+[q.pos for q in enemies if q is not e]
            for turn in (0,.55,-.55,1.1,-1.1,1.57,-1.57):
                a=angle+turn;x=e.x+math.cos(a)*speed*dt;y=e.y+math.sin(a)*speed*dt
                if clear_position(x,y,others,traffic):e.x,e.y,e.facing=x,y,a;break
        if g.health<=0:
            from horror import HOSPITAL
            g.health=15;g.horror.hospital_requested=True;g.enter_room(HOSPITAL);g.horror.event='Emergency transfer. Speak to the doctor.';return True
        return changed
