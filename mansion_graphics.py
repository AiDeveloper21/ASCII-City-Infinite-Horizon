"""Procedural mansion architecture and melee animation and portal effects."""
import math
import vtk
from mansion import FLOORS, BOUNDS, CREATURES, STAIR, STRIKES
from fight_animation import READY, BLOCK, HIT, mix, sample, moving_ready, apply_pose

def estate(parent):
    from graphics import box,group,sign3d,cylinder
    x1,y1,x2,y2=BOUNDS;x=(x1+x2)/2;y=(y1+y2)/2;w=x2-x1;d=y2-y1;h=8.4
    b=group(parent)
    box(b,(x,y,h/2),(w,d,h),'#b3a79c');box(b,(x,y,h+.16),(w+.4,d+.4,.32),'#3f4650')
    for z in (0.25,2.8,5.6,8.35):box(b,(x,y,z),(w+.16,d+.16,.19),'#554b49')
    for z in (1.45,4.15,6.95):
        for xx in (x-3,x-1.5,x+1.5,x+3):
            box(b,(xx,y1-.07,z),(1.05,.15,1.32),'#504941');box(b,(xx,y1-.16,z),(.87,.035,1.12),'#476277',.6)
            box(b,(xx,y1-.19,z),(.045,.03,1.12),'#c3b5a4')
        for yy in (y-3,y,y+3):
            for xx in (x1-.045,x2+.045):box(b,(xx,yy,z),(.10,1.25,1.20),'#425c70',.5)
    for xx in (x-1.28,x+1.28):
        cylinder(b,(xx,y1-.45,1.48),.15,2.96,'#d5cbbc',32)
    box(b,(x,y1-.47,3.04),(3.3,1.05,.25),'#6b6462');box(b,(x,y1-.07,1.05),(1.8,.18,2.1),'#293843')
    box(b,(x,y1-.21,2.31),(2.8,.15,.35),'#4a4544');sign3d(b,'VOSS ESTATE',(x,y1-.31,2.21),.18,'#f3dfac',0)
    return b

def stairs(parent,room):
    from graphics import box,sign3d
    # Symbolic stair landing is behind the interaction point; no collision mismatch.
    for i in range(4):box(parent,(12,.28+i*.18,.07+i*.07),(2.4,.18,.14+i*.14),'#4f5962')
    box(parent,(12,1.6,.027),(2.2,1.1,.026),'#947139')
    sign3d(parent,'STAIRS UP',(12,.44,1.10),.20,'#f0ce81',180)

class MansionFX:
    def __init__(self,r,map_r):
        from graphics import Character,box,group,sphere,tube
        from ghost_graphics import fierce_model
        self.guards=[];self.dots=[];self.charges=[]
        for i in range(4):
            model=Character(r,'civilian','#363f4e',res=32);armor=box(model.upper,(0,.145,1.03),(.32,.075,.31),'#555d6a',.3)
            plate=box(model.upper,(0,.19,1.08),(.16,.025,.06),'#ee9d59');plate.GetProperty().LightingOff()
            self.guards.append(model)
            dot=sphere(map_r,(0,0,.46),(.27,.27,.07),'#ff785f',16);dot.GetProperty().LightingOff();self.dots.append(dot)
            src=vtk.vtkRegularPolygonSource();src.SetNumberOfSides(56);src.SetNormal(0,0,1);src.GeneratePolygonOff();src.SetRadius(.75)
            mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(src.GetOutputPort());a=vtk.vtkActor();a.SetMapper(mapper);a.GetProperty().SetColor(1,.27,.17);a.GetProperty().SetLineWidth(4);a.GetProperty().LightingOff();r.AddActor(a);self.charges.append((src,a))
        self.impact=group(r)
        for i in range(8):
            ang=i*math.tau/8
            a=tube(self.impact,(.07*math.cos(ang),.07*math.sin(ang),0),(.26*math.cos(ang),.26*math.sin(ang),.07*(-1)**i),.014,'#ffd492',8);a.GetProperty().LightingOff()
        self.portal=group(r);self.rings=[]
        for radius in (1.20,1.05,.87):
            for j in range(48):
                a=j*math.tau/48;b=(j+1)*math.tau/48
                actor=tube(self.portal,(radius*math.cos(a),0,radius*math.sin(a)),(radius*math.cos(b),0,radius*math.sin(b)),.035,'#a581ff',10);actor.GetProperty().LightingOff();self.rings.append(actor)
        self.portal.SetPosition(12,2.05,1.5)
        self.core=sphere(self.portal,(0,0,0),(.86,.10,.86),'#6447bf',32);self.core.GetProperty().LightingOff();self.core.GetProperty().SetOpacity(.72)
        self.monsters=[fierce_model(r)[0] for _ in CREATURES]
        self.update(None)
    def update(self,g):
        m=g.mansion if g else None;active=bool(g and g.room in FLOORS);guards=m.guards if active else []
        for i,(model,dot,(src,ring)) in enumerate(zip(self.guards,self.dots,self.charges)):
            present=i<len(guards);model.root.SetVisibility(present);model.shadow.SetVisibility(present);dot.SetVisibility(present);ring.SetVisibility(present and guards[i].windup>0)
            if present:
                e=guards[i];model.pose(e.x,e.y,e.facing,g.elapsed*11,e.moving);dot.SetPosition(*e.pos,.46);src.SetCenter(e.x,e.y,.08);src.SetRadius(STRIKES[e.attack_kind].reach)
                if e.windup>0:
                    combat_pose(model,e.attack_kind, .5*(1-e.windup/(.58-e.floor*.08)))
                elif e.recovery>0:combat_pose(model,e.attack_kind,.5+.5*(1-e.recovery/.25))
                elif e.stagger>0:
                    apply_pose(model,mix(READY,HIT,min(1,e.stagger/.20)))
                else:apply_pose(model,moving_ready(g.elapsed*11) if e.moving else READY)
        hit=bool(active and m.flash>0 and m.beam);self.impact.SetVisibility(hit)
        if hit:self.impact.SetPosition(*m.beam,1.03);self.impact.SetScale(1.1-m.flash,1.1-m.flash,1.1-m.flash)
        breach=bool(active and g.room==FLOORS[2] and m.completed);self.portal.SetVisibility(breach)
        if breach:
            self.portal.SetScale(1,1,1);self.core.GetProperty().SetOpacity(.65+.1*math.sin(g.elapsed*5))
        for i,(a,(x,y)) in enumerate(zip(self.monsters,CREATURES)):
            a.SetVisibility(breach)
            if breach:
                t=min(1,max(0,(g.elapsed-getattr(m,'portal_started',-10)-i*.25)/1.2));a.SetPosition(12+(x-12)*t,2.8+(y-2.8)*t,.12*math.sin(g.elapsed*3+i));a.SetOrientation(0,0,0);a.SetScale(.45+.55*t,.45+.55*t,.45+.55*t)


def combat_pose(model,kind,phase=0.):
    apply_pose(model,sample(kind,phase))


def pose_player(model,g):
    m=g.mansion
    if g.room not in FLOORS or m.completed:return
    if m.action_time>0 and m.action:
        if m.aim and math.dist(m.aim,(g.x,g.y))>.01:
            angle=math.atan2(m.aim[1]-g.y,m.aim[0]-g.x)
            model.root.SetOrientation(0,0,math.degrees(angle)-90)
        strike=STRIKES[m.action]
        elapsed=strike.interval-m.action_time
        phase=.5*elapsed/strike.windup if elapsed<=strike.windup else .5+.5*(elapsed-strike.windup)/(strike.interval-strike.windup)
        combat_pose(model,m.action,phase)
    elif m.guards:
        pose=moving_ready(g.elapsed*11) if g.moving else READY
        if m.block_weight>0:pose=mix(pose,BLOCK,m.block_weight)
        if m.attack_flash>0 and not m.blocking:pose=mix(pose,HIT,min(1,m.attack_flash/.16))
        apply_pose(model,pose)
