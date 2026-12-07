"""Procedural supernatural effects for the existing VTK renderer."""
import math
import vtk
from ghosthunt import CENTRE_BOUNDS

def centre_building(parent):
    from graphics import box,group,sign3d
    x1,y1,x2,y2=CENTRE_BOUNDS;x,y=(x1+x2)/2,(y1+y2)/2;w,d=x2-x1,y2-y1
    b=group(parent);box(b,(x,y,1.5),(w,d,3),'#526d7b');box(b,(x,y,3.07),(w+.18,d+.18,.18),'#273a49')
    for side in (-1,1):
        xx=x+side*.91
        box(b,(xx,y2+.02,1.12),(.64,.08,1.35),'#203a4f',.6)
        box(b,(xx,y2+.09,1.8),(.68,.09,.08),'#69e2d7')
    box(b,(x,y2+.05,.9),(1.03,.12,1.8),'#233c4b');box(b,(x,y2+.14,2.31),(w,.19,.56),'#253e51')
    sign3d(b,'GHOST BUSTER',(x,y2+.25,2.28),.15,'#9df8e6',180)
    sign3d(b,'CENTRE',(x,y2+.25,2.07),.13,'#e1f1f7',180)
    for xx in (x-.8,x+.8):box(b,(xx,y2+.16,2.75),(.2,.16,.2),'#c7f9ff')
    return b

def cylinders(parent,x,y,a,b):
    from graphics import box,cylinder,sphere
    box(parent,(x,y,.09),(a,b,.18),'#243b4a')
    for i in range(2):
        xx=x+(i-.5)*a*.5
        cylinder(parent,(xx,y,.24),.31,.16,'#607481',32)
        shell=cylinder(parent,(xx,y,.83),.26,1.08,'#68b8d5',36);shell.GetProperty().SetOpacity(.55)
        orb=sphere(parent,(xx,y,.85),(.15,.15,.31),'#91f7d6',24);orb.GetProperty().LightingOff()
        cylinder(parent,(xx,y,1.40),.31,.18,'#566b7c',32)
        cylinder(parent,(xx,y,1.52),.19,.07,'#e1bb75',32)

def ghost_model(parent):
    from graphics import group,sphere,box
    g=group(parent);parts=[]
    def piece(pos,scale,res=28,opacity=.78):
        a=sphere(g,pos,scale,'#80caff',res);a.GetProperty().SetOpacity(opacity);a.GetProperty().LightingOff();parts.append(a);return a
    piece((0,0,1.42),(.26,.23,.31));piece((0,0,1.0),(.35,.27,.41))
    piece((0,0,.62),(.23,.20,.29));piece((.09,0,.39),(.13,.14,.23));piece((.20,0,.24),(.075,.09,.12))
    for side in (-1,1):
        piece((side*.38,.03,1.04),(.22,.13,.13));piece((side*.54,.04,.94),(.15,.12,.13))
        for y in (-.205,.205):
            a=sphere(g,(side*.10,y,1.46),(.065,.043,.078),'#0c1e35',24);a.GetProperty().LightingOff()
            a=sphere(g,(side*.10,y*1.13,1.48),(.026,.016,.035),'#ebffff',16);a.GetProperty().LightingOff()
    return g,parts

def equipment(parent):
    from graphics import group,box,cylinder,sphere
    g=group(parent)
    # Fictional handheld emitter, mounted beside the avatar in combat.
    box(g,(.30,.24,.91),(.16,.40,.17),'#334754');box(g,(.30,.16,.83),(.10,.12,.21),'#1d2b35')
    for x in (.25,.35):
        a=box(g,(x,.37,.94),(.045,.18,.055),'#79e9de');a.GetProperty().LightingOff()
    cells=[]
    for i in range(3):
        x=(i-1)*.12
        cylinder(g,(x,-.26,.96),.052,.40,'#334958',24)
        cell=cylinder(g,(x,-.26,.98),.056,.27,'#668391',24);cell.GetProperty().LightingOff();cells.append(cell)
        cylinder(g,(x,-.26,1.17),.063,.06,'#b4bcc4',24)
    return g,cells

def fierce_model(parent):
    from graphics import group,sphere,box,tube,mesh
    root=group(parent);parts=[];arms=[]
    def body(pos,scale,c='#3b4058'):
        a=sphere(root,pos,scale,c,32);parts.append(a);return a
    body((0,0,1.47),(.24,.22,.30),'#525567');body((0,0,1.03),(.34,.23,.44));body((0,0,.56),(.18,.15,.34));body((.13,0,.28),(.09,.09,.23))
    # Torn spectral shroud; irregular pointed hem and layered cloth.
    vertices=[];faces=[];n=32
    for ring,z,rx,ry in ((0,1.28,.38,.28),(1,.86,.35,.29),(2,.44,.28,.23),(3,.16,.22,.18)):
        for j in range(n):
            a=j*math.tau/n;r=1+.13*math.sin(j*2.6+ring);zz=z+(.18*math.sin(j*2.2) if ring==3 else .035*math.sin(j*1.8))
            vertices.append((rx*r*math.cos(a),ry*r*math.sin(a),zz))
    for ring in range(3):
        for j in range(n):
            k=(j+1)%n;a=ring*n+j;b=ring*n+k;c=(ring+1)*n+k;d=(ring+1)*n+j;faces.extend(((a,b,c),(a,c,d)))
    shroud=mesh(root,vertices,faces,'#252a38',.08,True);parts.append(shroud)
    # Angular brows, glowing eyes and a jagged, open mouth.
    body((0,.225,1.33),(.135,.045,.12),'#15151b')
    for side in (-1,1):
        eye=sphere(root,(side*.112,.217,1.53),(.073,.038,.047),'#ff4935',24);eye.GetProperty().LightingOff()
        tube(root,(side*.048,.245,1.59),(side*.20,.24,1.64),.038,'#171c28',12)
        tube(root,(side*.20,0,1.71),(side*.38,-.02,2.0),.065,'#33323c',16)
        arm=group(root,(side*.25,.015,1.12));arms.append((arm,side))
        a=sphere(arm,(side*.12,0,-.02),(.26,.13,.17),'#3b4058',32);parts.append(a)
        a=sphere(arm,(side*.33,.095,-.13),(.15,.14,.15),'#3b4058',32);parts.append(a)
        for j in range(3):
            tube(arm,(side*(.33+j*.044),.175,-.13),(side*(.40+j*.053),.335,-.28),.024,'#b4b1a9',10)
        for j in range(2):tube(root,(side*(.045+j*.054),.26,1.40),(side*(.045+j*.054),.27,1.32),.018,'#d8d4ba',10)
    return root,parts,arms

class HuntFX:
    def __init__(self,renderer):
        self.ghost,self.parts=ghost_model(renderer);self.fierce,self.fierce_parts,self.fierce_arms=fierce_model(renderer);
        from graphics import sphere,group
        self.stains=[sphere(renderer,(0,0,.04),(.23,.14,.009),'#8d1826',16) for _ in range(18)]
        self.injury=group(renderer)
        for x,y,z in ((.12,-.20,1.02),(-.13,-.20,.96),(.18,.20,1.10)):
            sphere(self.injury,(x,y,z),(.065,.022,.09),'#831d2b',16)
        self.weapon,self.cells=equipment(renderer)
        parts=self.weapon.GetParts();parts.InitTraversal();self.old_emitter=[parts.GetNextProp3D() for _ in range(4)]
        self.line=vtk.vtkLineSource();m=vtk.vtkPolyDataMapper();m.SetInputConnection(self.line.GetOutputPort());self.beam=vtk.vtkActor();self.beam.SetMapper(m)
        p=self.beam.GetProperty();p.SetColor(.34,.98,.90);p.SetLineWidth(5);p.LightingOff();renderer.AddActor(self.beam)
        self.extra_models=[fierce_model(renderer) for _ in range(3)]
        self.update(None)
    def update(self,g):
        h=g.active_hunt if g is not None and g.hunt_active else None;ghost=h.ghost if h else None
        hard=bool(g and g.horror_active);self.fierce.SetVisibility(bool(hard and ghost));self.injury.SetVisibility(bool(hard and g.horror.injured))
        if hard:self.injury.SetPosition(g.x,g.y,.01);self.injury.SetOrientation(0,0,math.degrees(g.facing)-90)
        blood=g.horror.blood if hard and g.room else []
        for i,a in enumerate(self.stains):
            a.SetVisibility(i<len(blood))
            if i<len(blood):a.SetPosition(*blood[i],.037)
        self.ghost.SetVisibility(bool(ghost and not hard));self.weapon.SetVisibility(bool(h and h.joined and not h.completed and g.room and g.room!='ghost_centre' and (not hard or ghost)))
        self.beam.SetVisibility(bool(ghost and not hard and h.flash>0 and h.beam_end))
        for a in self.old_emitter:a.SetVisibility(not hard)
        if g and h:
            self.weapon.SetPosition(g.x,g.y,.01);self.weapon.SetOrientation(0,0,math.degrees(g.facing)-90)
            for i,cell in enumerate(self.cells):cell.GetProperty().SetColor(*((.32,1,.68) if i<h.captured else (.38,.51,.57)))
        extras=h.extras if hard and g.room else []
        for i,(root,parts,arms) in enumerate(self.extra_models):
            root.SetVisibility(i<len(extras))
            if i>=len(extras):continue
            e=extras[i];root.SetPosition(e.x,e.y,.12+.09*math.sin(g.elapsed*5+i));root.SetOrientation(0,0,math.degrees(math.atan2(g.y-e.y,g.x-e.x))-90)
            for a in parts:a.GetProperty().SetColor(*((.75,.72,.46) if e.weak else (.55,.12,.16) if e.windup else (.30,.34,.42)))
            for a,side in arms:a.SetOrientation(-25 if e.windup else 0,side*26 if e.weak else side*(-42 if e.windup else 8*math.sin(g.elapsed*6)),side*32 if e.windup else side*12*math.sin(g.elapsed*5))
        if not ghost:return
        self.ghost.SetPosition(ghost.x,ghost.y,.12+.09*math.sin(g.elapsed*4));self.ghost.SetOrientation(0,0,math.degrees(math.atan2(g.y-ghost.y,g.x-ghost.x))-90)
        if hard:
            self.fierce.SetPosition(ghost.x,ghost.y,.12+.09*math.sin(g.elapsed*5));self.fierce.SetOrientation(0,0,math.degrees(math.atan2(g.y-ghost.y,g.x-ghost.x))-90)
            color=(.75,.72,.46) if ghost.weak else (.55,.12,.16) if ghost.windup else (.30,.34,.42)
            for a in self.fierce_parts:a.GetProperty().SetColor(*color)
            for a,side in self.fierce_arms:
                if ghost.weak:a.SetOrientation(0,side*26,0)
                elif ghost.windup:a.SetOrientation(-25,side*(-42 if ghost.attack_type=='shockwave' else -18),side*32)
                elif ghost.recovery>.44:a.SetOrientation(-30,side*10,side*67)
                else:a.SetOrientation(0,side*8*math.sin(g.elapsed*6),side*12*math.sin(g.elapsed*5))
        colors=((.48,.81,1),(.75,.49,1),(.44,1,.78));color=(.94,.98,.69) if ghost.weak else colors[ghost.kind]
        for a in self.parts:a.GetProperty().SetColor(*color)
        if h.beam_end and h.flash>0:
            self.line.SetPoint1(g.x,g.y,1.0);self.line.SetPoint2(*h.beam_end,1.18)
