"""Post-breach monsters, warning rings and street energy beams."""
import math
import vtk

class InvasionFX:
    def __init__(self,r,map_r):
        from graphics import sphere,rgb
        from ghost_graphics import fierce_model
        self.models=[]
        for _ in range(3):
            root,parts,arms=fierce_model(r);root.SetVisibility(False)
            dot=sphere(map_r,(0,0,.47),(.52,.52,.08),'#ef64aa',16);dot.GetProperty().LightingOff();dot.SetVisibility(False)
            src=vtk.vtkRegularPolygonSource();src.SetNumberOfSides(48);src.SetNormal(0,0,1);src.GeneratePolygonOff();src.SetRadius(1.65)
            mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(src.GetOutputPort());ring=vtk.vtkActor();ring.SetMapper(mapper);ring.GetProperty().LightingOff();ring.GetProperty().SetColor(*rgb('#ff475d'));ring.GetProperty().SetLineWidth(4);ring.SetVisibility(False);r.AddActor(ring)
            self.models.append((root,parts,arms,dot,src,ring))
        self.line=vtk.vtkLineSource();tube=vtk.vtkTubeFilter();tube.SetInputConnection(self.line.GetOutputPort());tube.SetRadius(.035);tube.SetNumberOfSides(12);mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(tube.GetOutputPort());self.beam=vtk.vtkActor();self.beam.SetMapper(mapper);self.beam.GetProperty().LightingOff();self.beam.SetVisibility(False);r.AddActor(self.beam);self.tube=tube
        self.impact=sphere(r,(0,0,0),(.13,.13,.13),'#e9fffb',20);self.impact.GetProperty().LightingOff();self.impact.SetVisibility(False)
        # A faceted diamond hovering above a decorative circle; no collision obstacle.
        from graphics import group,mesh,box
        from invasion import DIAMOND_POS,PROTECTION_RADIUS
        self.diamond=group(r,(*DIAMOND_POS,1.02))
        verts=[(0,0,.43)]+[(.30*math.cos(i*math.tau/8),.30*math.sin(i*math.tau/8),.12) for i in range(8)]+[(.23*math.cos(i*math.tau/8),.23*math.sin(i*math.tau/8),-.06) for i in range(8)]+[(0,0,-.46)]
        for i in range(8):
            a,b=i+1,(i+1)%8+1;c,d=a+8,b+8
            for j,face in enumerate(((0,a,b),(a,c,d),(a,d,b),(c,17,d))):
                facet=mesh(self.diamond,verts,[face],('#c4ffff','#4ee9ef','#1389b3','#71b9ff')[(i+j)%4],.8,False);facet.GetProperty().LightingOff()
        self.diamond.SetVisibility(False)
        self.diamond_dot=sphere(map_r,(*DIAMOND_POS,.55),(.34,.34,.06),'#65fff2',16);self.diamond_dot.GetProperty().LightingOff();self.diamond_dot.SetVisibility(False)
        self.aura_source=vtk.vtkRegularPolygonSource();self.aura_source.SetNumberOfSides(96);self.aura_source.SetNormal(0,0,1);self.aura_source.GeneratePolygonOff();self.aura_source.SetRadius(PROTECTION_RADIUS)
        mapper=vtk.vtkPolyDataMapper();mapper.SetInputConnection(self.aura_source.GetOutputPort());self.aura=vtk.vtkActor();self.aura.SetMapper(mapper);self.aura.GetProperty().LightingOff();self.aura.GetProperty().SetColor(*rgb('#65fff2'));self.aura.GetProperty().SetOpacity(.42);self.aura.GetProperty().SetLineWidth(2);self.aura.SetVisibility(False);r.AddActor(self.aura)
        self.ward=sphere(r,(0,0,0),(.10,.10,.15),'#79fff1',20);self.ward.GetProperty().LightingOff();self.ward.SetVisibility(False)
    def update(self,g):
        from graphics import rgb
        from invasion import DIAMOND_ROOM,DIAMOND_POS
        pickup=g.invasion_active and not g.invasion.diamond and g.room==DIAMOND_ROOM
        self.diamond.SetVisibility(pickup);self.diamond_dot.SetVisibility(pickup)
        if pickup:
            self.diamond.SetPosition(*DIAMOND_POS,1.02+.10*math.sin(g.elapsed*2));self.diamond.SetOrientation(0,0,g.elapsed*45)
        protected=g.invasion_active and g.invasion.diamond and not g.room and not g.driving.campus
        self.aura.SetVisibility(protected);self.ward.SetVisibility(protected)
        if protected:
            self.aura_source.SetCenter(g.x,g.y,.075);self.ward.SetPosition(g.x+.65*math.cos(g.elapsed*2),g.y+.65*math.sin(g.elapsed*2),1.05)
        enemies=g.street_creatures
        for i,(root,parts,arms,dot,src,ring) in enumerate(self.models):
            present=i<len(enemies);root.SetVisibility(present);dot.SetVisibility(present);ring.SetVisibility(present and enemies[i].windup>0)
            if not present:continue
            e=enemies[i];root.SetPosition(e.x,e.y,.10+.08*math.sin(g.elapsed*5+i));root.SetOrientation(0,0,math.degrees(e.facing)-90);root.SetScale(1.1,1.1,1.1)
            dot.SetPosition(e.x,e.y,.47);src.SetCenter(e.x,e.y,.11)
            for a in parts:a.GetProperty().SetColor(*rgb('#8f354b' if e.windup else '#51466b'))
            for a,side in arms:a.SetOrientation(-30 if e.windup else 0,side*(-38 if e.windup else 9*math.sin(g.elapsed*7)),side*25 if e.windup else side*8*math.sin(g.elapsed*6))
        inv=g.invasion;firing=bool(g.invasion_active and not g.room and not g.driving.campus and inv.flash>0 and inv.beam)
        self.beam.SetVisibility(firing);self.impact.SetVisibility(firing)
        if firing:
            weapon=g.horror.arsenal.weapon;self.beam.GetProperty().SetColor(*rgb(weapon.color));self.tube.SetRadius(weapon.width);self.line.SetPoint1(g.x,g.y,1.05);self.line.SetPoint2(*inv.beam,1.25);self.impact.SetPosition(*inv.beam,1.25)


def dress_ally(model,role):
    from graphics import sphere,tube,mesh,box
    root=model.upper
    if role=='Sorcerer Supreme':
        # A long curved ceremonial cloak, gilded collar and arcane staff.
        mesh(root,[(-.22,-.13,1.22),(.22,-.13,1.22),(-.36,-.26,.28),(.36,-.26,.28),(-.24,-.15,.30),(.24,-.15,.30)],[(0,2,3),(0,3,1),(0,4,2),(1,3,5)],'#30224f',.2,False)
        for side in (-1,1):tube(root,(side*.16,.12,1.22),(side*.045,.17,1.05),.023,'#d7b15b',16)
        gem=sphere(root,(0,.17,1.05),(.052,.025,.057),'#bc92ff',24);gem.GetProperty().LightingOff()
        tube(root,(.40,.12,.08),(.40,.12,1.80),.032,'#68533e',16)
        orb=sphere(root,(.40,.12,1.84),(.10,.10,.13),'#b195ff',24);orb.GetProperty().LightingOff()
    elif role=='Healer':
        for side in (-1,1):
            tube(root,(side*.17,.115,1.22),(side*.055,.156,.77),.024,'#e2f1dc',16)
        box(root,(-.12,.15,1.06),(.085,.023,.085),'#f0f4df')
        for w,h in ((.045,.014),(.014,.045)):
            a=box(root,(-.12,.169,1.06),(w,.012,h),'#2d9e79');a.GetProperty().LightingOff()
