"""Reusable, world-space laser meshes and supply pickups for VTK."""
import math
import vtk
from combat import WEAPONS, LOCATIONS

class CombatFX:
    def __init__(self,renderer):
        from graphics import actor, box, group, sphere, cylinder, tube
        self.line=vtk.vtkLineSource();self.layers=[]
        for radius,opacity in ((.085,.15),(.045,.50),(.018,1.)):
            t=vtk.vtkTubeFilter();t.SetInputConnection(self.line.GetOutputPort());t.SetRadius(radius);t.SetNumberOfSides(12);t.CappingOn()
            m=vtk.vtkPolyDataMapper();m.SetInputConnection(t.GetOutputPort());a=vtk.vtkActor();a.SetMapper(m);a.GetProperty().LightingOff();a.GetProperty().SetOpacity(opacity);renderer.AddActor(a);self.layers.append((a,t,radius,opacity))
        self.muzzle=sphere(renderer,(0,0,0),(.12,.12,.12),'#dfffff',20);self.impact=sphere(renderer,(0,0,0),(.16,.16,.16),'#ffffff',20)
        self.sparks=[sphere(renderer,(0,0,0),(.032,.032,.032),'#ffffff',12) for _ in range(10)]
        for a in [self.muzzle,self.impact]+self.sparks:a.GetProperty().LightingOff()
        self.ring_source=vtk.vtkRegularPolygonSource();self.ring_source.SetNumberOfSides(80);self.ring_source.GeneratePolygonOff();self.ring_source.SetNormal(0,0,1)
        m=vtk.vtkPolyDataMapper();m.SetInputConnection(self.ring_source.GetOutputPort());self.ring=vtk.vtkActor();self.ring.SetMapper(m);self.ring.GetProperty().SetColor(1,.19,.24);self.ring.GetProperty().SetLineWidth(4);self.ring.GetProperty().LightingOff();renderer.AddActor(self.ring)
        self.extra_rings=[]
        for _ in range(3):
            src=vtk.vtkRegularPolygonSource();src.SetNumberOfSides(64);src.GeneratePolygonOff();src.SetNormal(0,0,1)
            mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(src.GetOutputPort());ring=vtk.vtkActor();ring.SetMapper(mapper);ring.GetProperty().SetColor(1,.19,.24);ring.GetProperty().SetLineWidth(4);ring.GetProperty().LightingOff();renderer.AddActor(ring);self.extra_rings.append((src,ring))
        self.pickup=group(renderer);box(self.pickup,(0,0,.23),(.72,.53,.43),'#243c4e',.3)
        for x in (-.29,.29):box(self.pickup,(x,0,.245),(.08,.55,.47),'#74848c')
        self.pickup_glow=box(self.pickup,(0,0,.46),(.52,.32,.045),'#80eeed');self.pickup_glow.GetProperty().LightingOff()
        self.pickup_beacon=cylinder(self.pickup,(0,0,.88),.055,.82,'#80eeed',16);self.pickup_beacon.GetProperty().LightingOff();self.pickup_beacon.GetProperty().SetOpacity(.65)
        self.emitters=[];self.tips=[]
        for i,w in enumerate(WEAPONS):
            a=group(renderer);length=(.44,.62,.50,.76)[i];box(a,(.30,.27,.96),(.19,length,.19),'#303e50',.35)
            for x in (.23,.37):
                rail=box(a,(x,.32,.99),(.037,length*.82,.045),w.color);rail.GetProperty().LightingOff()
            tip=.27+length/2
            for offset in ((0,) if i!=2 else (-.055,.055)):
                b=tube(a,(.30+offset,tip-.10,.96),(.30+offset,tip+.12,.96),.055 if i!=3 else .08,'#8c9da8',16)
                c=sphere(a,(.30+offset,tip+.12,.96),(.04,.035,.04),w.color,16);c.GetProperty().LightingOff()
            self.emitters.append(a);self.tips.append(tip+.12)
        self.update(None)
    def update(self,g):
        from graphics import rgb
        active=bool(g and g.horror_active);h=g.horror if active else None;ghost=h.ghost if h else None
        firing=bool(ghost and h.flash>0 and h.beam_end);selected=h.arsenal.selected if h else 0
        aim=math.atan2(ghost.y-g.y,ghost.x-g.x) if ghost else 0
        for i,a in enumerate(self.emitters):
            a.SetVisibility(bool(ghost and i==selected))
            if ghost:a.SetPosition(g.x,g.y,.01);a.SetOrientation(0,0,math.degrees(aim)-90)
        for a,t,r,opacity in self.layers:a.SetVisibility(firing)
        for a in [self.muzzle,self.impact]+self.sparks:a.SetVisibility(firing)
        if firing:
            w=WEAPONS[h.shot_weapon];tip=self.tips[h.shot_weapon];fx,fy=math.cos(aim),math.sin(aim)
            start=(g.x+fx*tip+fy*.30,g.y+fy*tip-fx*.30, .97);end=(*h.beam_end,1.18)
            self.line.SetPoint1(*start);self.line.SetPoint2(*end);self.line.Modified();color=rgb(w.color)
            fade=min(1,h.flash/.065)
            for i,(a,t,r,opacity) in enumerate(self.layers):
                t.SetRadius(r*w.width/.035);a.GetProperty().SetColor(*(color if i<2 else (.93,1.,1.)));a.GetProperty().SetOpacity(opacity*fade)
            for a,pos in ((self.muzzle,start),(self.impact,end)):
                a.SetPosition(*pos);a.GetProperty().SetColor(*color);a.GetProperty().SetOpacity(fade)
            for i,a in enumerate(self.sparks):
                theta=i*math.tau/len(self.sparks)+g.elapsed*4;spread=.12+.45*(1-fade)
                a.SetPosition(end[0]+math.cos(theta)*spread,end[1]+math.sin(theta)*spread,end[2]+.11*math.sin(theta*2));a.GetProperty().SetColor(*color);a.GetProperty().SetOpacity(fade)
        telegraph=bool(ghost and ghost.windup>0 and not ghost.weak);self.ring.SetVisibility(telegraph)
        if telegraph:
            self.ring_source.SetCenter(ghost.x,ghost.y,.06);self.ring_source.SetRadius(3.35 if ghost.attack_type=='shockwave' else 2.35);self.ring.GetProperty().SetOpacity(.8)
        extras=h.extras if active and g.room else []
        for i,(src,ring) in enumerate(self.extra_rings):
            e=extras[i] if i<len(extras) else None;ring.SetVisibility(bool(e and e.windup>0 and not e.weak))
            if e:src.SetCenter(e.x,e.y,.06);src.SetRadius(3.35 if e.attack_type=='shockwave' else 2.35)
        point=g.weapon_pickup if active else None;self.pickup.SetVisibility(bool(point))
        if point:
            self.pickup.SetPosition(*point,0);c=rgb(WEAPONS[LOCATIONS[g.room]].color);self.pickup_glow.GetProperty().SetColor(*c);self.pickup_beacon.GetProperty().SetColor(*c)
