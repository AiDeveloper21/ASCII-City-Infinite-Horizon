"""High-density procedural meshes and depth-buffered OpenGL rendering via VTK."""
import math, random
import interiors as indoor
from room_graphics import build_room
from district import BOUNDS, ROADS
from district_graphics import build_district
from ghost_graphics import centre_building, HuntFX
from ghosthunt import CENTRE_BOUNDS
import vtk
from materials import apply, sky_environment
from daylight import add_streetlamp, EnvironmentLighting
from driving import SCHOOL, CAMPUS, ENTRY, EXIT, EXIT_GATE, START, INSTRUCTOR, CONES, GATES, PARK
from game import BUILDINGS, APT_WALLS, TARGETS, W, H, CARS, PLAZA, CAR_WALLS, SCENERY

RES=48

def rgb(c):
    return tuple(int(c[i:i+2],16)/255 for i in (1,3,5)) if isinstance(c,str) else c

def actor(source,c,pos=(0,0,0),scale=(1,1,1),shiny=.12):
    source.Update(); mapper=vtk.vtkPolyDataMapper(); mapper.SetInputConnection(source.GetOutputPort()); mapper.ScalarVisibilityOff()
    a=vtk.vtkActor();a.SetMapper(mapper);a.SetPosition(*pos);a.SetScale(*scale)
    p=a.GetProperty();p.SetColor(*rgb(c));p.SetInterpolationToPhong();p.SetAmbient(.25);p.SetDiffuse(.78);p.SetSpecular(shiny);p.SetSpecularPower(32)
    apply(a,source,c,shiny)
    return a

def sphere(parent,pos,scale,c,res=RES,shiny=.12):
    s=vtk.vtkSphereSource();s.SetRadius(1);s.SetThetaResolution(res);s.SetPhiResolution(res)
    a=actor(s,c,pos,scale,shiny);parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a);return a

def box(parent,pos,size,c,shiny=.05):
    s=vtk.vtkCubeSource();s.SetXLength(size[0]);s.SetYLength(size[1]);s.SetZLength(size[2]);a=actor(s,c,pos,shiny=shiny)
    parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a);return a

def cylinder(parent,pos,r,h,c,n=48,axis=(0,0,1)):
    s=vtk.vtkCylinderSource();s.SetRadius(r);s.SetHeight(h);s.SetResolution(n);a=actor(s,c,pos)
    # cylinder default axis +Y; rotate to world +Z or +X
    if axis==(0,0,1):a.RotateX(90)
    elif axis==(1,0,0):a.RotateZ(90)
    parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a);return a

def tube(parent,p1,p2,r,c,n=24):
    l=vtk.vtkLineSource();l.SetPoint1(*p1);l.SetPoint2(*p2);s=vtk.vtkTubeFilter();s.SetInputConnection(l.GetOutputPort());s.SetRadius(r);s.SetNumberOfSides(n);s.CappingOn();a=actor(s,c)
    parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a);return a

def group(parent=None,pos=(0,0,0)):
    a=vtk.vtkAssembly();a.SetPosition(*pos)
    if parent is not None:
        parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a)
    return a

def text2d(renderer,text,pos,size=16,color='#ffffff'):
    a=vtk.vtkTextActor();a.SetInput(text);a.GetPositionCoordinate().SetCoordinateSystemToNormalizedViewport();a.SetPosition(*pos)
    p=a.GetTextProperty();p.SetFontFamilyToArial();p.SetFontSize(size);p.SetColor(*rgb(color));p.SetBold(True);p.SetShadow(False);renderer.AddViewProp(a);return a

class Character:
    def __init__(self,renderer,kind='player',color='#9e725b',skin='#b88363',res=RES):
        self.root=group(renderer);self.limbs=[];self.joints={};self.kind=kind
        jacket='#254f48' if kind=='player' else '#243c63' if kind=='police' else color
        pants='#29323b' if kind!='police' else '#1d2c42';shoe='#e4e4df' if kind=='player' else '#262930'
        def S(parent,pos,scale,c,shiny=.08):return sphere(parent,pos,scale,c,res,shiny)
        root=self.root
        # Layered, tapered sculpted anatomy and clothing, smooth normals.
        S(root,(0,0,.74),(.195,.135,.15),pants)
        self.torso=group(root,(0,0,.76));self.upper=group(self.torso,(0,0,-.76));root=self.upper
        S(root,(0,0,.99),(.218,.144,.28),jacket)
        S(root,(0,.015,1.13),(.25,.143,.14),jacket)
        S(root,(0,0,1.29),(.077,.074,.103),skin)
        S(root,(0,.012,1.43),(.145,.123,.183),skin)
        S(root,(0,.032,1.37),(.119,.093,.104),skin)
        S(root,(0,.115,1.424),(.039,.042,.061),skin)
        S(root,(0,.147,1.398),(.043,.028,.023),skin)
        for side in (-1,1):
            S(root,(side*.142,.005,1.43),(.033,.044,.058),skin)
            S(root,(side*.056,.115,1.465),(.035,.014,.018),'#eee8dc',.2)
            S(root,(side*.056,.128,1.465),(.013,.009,.014),'#332921',.28)
            S(root,(side*.056,.119,1.491),(.043,.014,.009),'#292326')
        S(root,(0,.135,1.363),(.047,.013,.008),'#774a43')
        # Hair cap plus separate swept locks; facial features are geometry, not sprites.
        S(root,(0,-.016,1.535),(.151,.125,.105),'#25252a')
        S(root,(0,-.081,1.464),(.145,.055,.115),'#25252a')
        for i in range(8):
            x=-.12+i*.034
            a=S(root,(x,.035,1.565),(.034,.088,.049),'#303137' if i%2 else '#26272b');a.RotateY(-18)
        if kind=='police':
            S(root,(0,0,1.57),(.175,.145,.06),'#233d61');S(root,(0,.118,1.55),(.145,.095,.018),'#15253d')
            box(root,(-.11,.142,1.15),(.057,.012,.064),'#e1b752')
        # Collar, zipper, pockets and seams.
        for side in (-1,1):
            tube(root,(side*.09,.11,1.24),(side*.027,.148,1.11),.022,'#3b6054' if kind=='player' else jacket)
            box(root,(side*.105,.132,.99),(.105,.025,.085),jacket);tube(root,(side*.15,.151,1.025),(side*.055,.151,1.025),.006,'#9fa99a')
        tube(root,(0,.148,.79),(0,.153,1.14),.009,'#c3b69c')
        if kind=='player':
            S(root,(0,-.175,1.02),(.196,.115,.235),'#745237');S(root,(0,-.259,.945),(.145,.052,.115),'#92704b')
            for side in (-1,1):
                tube(root,(side*.13,-.18,1.19),(side*.14,.13,1.16),.025,'#a78b66')
                tube(root,(side*.14,.13,1.16),(side*.14,.15,.88),.026,'#a78b66')
            tube(root,(-.12,-.302,.985),(.12,-.302,.985),.008,'#c4a878')
        for side in (-1,1):
            leg=group(self.root,(side*.105,0,.76));self.limbs.append((leg,side,1))
            knee=group(leg,(0,0,-.34));self.joints[(side,1)]=knee
            S(leg,(0,0,-.17),(.098,.105,.22),pants);S(knee,(0,0,0),(.081,.084,.09),pants);S(knee,(0,0,-.09),(.078,.083,.19),pants)
            S(knee,(0,.054,-.33),(.092,.153,.071),shoe);S(knee,(0,.058,-.373),(.095,.155,.028),'#2a3339')
            if kind=='player':
                box(leg,(side*.081,0,-.18),(.028,.115,.135),'#39434b')
                for j in range(3):tube(knee,(-.045,.052+j*.023,-.273),(.045,.052+j*.023,-.273),.004,'#b3b8b8',12)
            arm=group(root,(side*.235,0,1.16));self.limbs.append((arm,side,-1))
            elbow=group(arm,(side*.018,0,-.22));self.joints[(side,-1)]=elbow
            S(arm,(side*.018,0,-.105),(.081,.089,.155),jacket);S(elbow,(0,0,0),(.066,.071,.075),jacket);S(elbow,(side*.007,.008,-.065),(.066,.072,.123),jacket)
            S(elbow,(side*.007,.015,-.194),(.051,.063,.076),skin)
            for j in range(4):S(elbow,(side*.007-.031+j*.02,.037,-.235),(.012,.025,.037),skin)
            S(elbow,(side*.007-side*.041,.052,-.192),(.019,.027,.045),skin)
        self.shadow=sphere(renderer,(0,0,.014),(.34,.24,.012),'#454c44',32,0);self.shadow.GetProperty().SetOpacity(.23)
    def pose(self,x,y,facing,phase=0,moving=False):
        self.root.SetPosition(x,y,.01+(.023*abs(math.sin(phase)) if moving else 0));self.root.SetOrientation(0,0,math.degrees(facing)-90)
        self.shadow.SetPosition(x,y,.014)
        self.torso.SetOrientation(0,0,0)
        for a,side,sign in self.limbs:
            a.SetOrientation(side*sign*math.sin(phase)*26 if moving else 0,0,0)
            self.joints[(side,sign)].SetOrientation(0,0,0)

def mesh(parent,vertices,faces,color,shiny=.2,smooth=True):
    points=vtk.vtkPoints(); cells=vtk.vtkCellArray()
    for pt in vertices:points.InsertNextPoint(*pt)
    for face in faces:
        cells.InsertNextCell(len(face))
        for i in face:cells.InsertCellPoint(i)
    data=vtk.vtkPolyData();data.SetPoints(points);data.SetPolys(cells)
    normals=vtk.vtkPolyDataNormals();normals.SetInputData(data);normals.ConsistencyOn();normals.AutoOrientNormalsOn()
    if smooth:normals.SplittingOff()
    else:normals.SplittingOn()
    return add_actor(parent,actor(normals,color,shiny=shiny))

def add_actor(parent,a):
    parent.AddPart(a) if isinstance(parent,vtk.vtkAssembly) else parent.AddActor(a)
    return a

def body_mesh(parent,sections,color):
    # Longitudinal cross sections: x, half-width, lower height, upper height.
    # Rounded shoulders, curved rocker panels, tapered nose and tail.
    verts=[];n=24
    for x,w,lo,hi in sections:
        for i in range(n):
            t=i*math.tau/n; c=math.cos(t);v=math.sin(t)
            # Superellipse produces a sculpted, automotive body silhouette.
            verts.append((x,w*math.copysign(abs(c)**.5,c),(lo+hi)/2+(hi-lo)/2*math.copysign(abs(v)**.62,v)))
    faces=[tuple(reversed(range(n)))]
    for j in range(len(sections)-1):
        for i in range(n):faces.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
    faces.append(tuple((len(sections)-1)*n+i for i in range(n)))
    return mesh(parent,verts,faces,color,.65)

def make_car(r,x,y,c,index):
    car=group(r,(x,y,.035));glass='#263f54';rubber='#1c2229';chrome='#b6c2cb'
    shadow=sphere(car,(0,0,.008),(1.08,.45,.008),'#313c3c',32,0);shadow.GetProperty().SetOpacity(.25)
    # A closed, smooth body shell with shaped front, rear, sill and shoulder lines.
    body_mesh(car,[(-1.02,.28,.20,.37),(-.96,.39,.15,.43),(-.79,.43,.13,.48),(-.47,.43,.13,.48),
                   (0,.44,.13,.45),(.48,.43,.13,.45),(.79,.42,.15,.40),(.96,.38,.17,.34),(1.03,.29,.20,.30)],c)
    # Separate cabin shell and individually modeled windows.
    body_mesh(car,[(-.69,.29,.38,.46),(-.49,.35,.40,.60),(-.31,.32,.41,.74),(.14,.32,.41,.74),(.35,.34,.40,.64),(.59,.31,.39,.45)],glass)
    body_mesh(car,[(-.34,.28,.707,.744),(-.24,.32,.715,.763),(.10,.32,.715,.765),(.22,.28,.706,.742)],c)
    for side in (-1,1):
        # Window frames, center pillars, belt line, door outline and handles.
        for x1,z1,x2,z2 in [(-.61,.45,-.31,.73),(.54,.45,.20,.73),(-.31,.73,.20,.73),(-.61,.45,.54,.45),(-.06,.45,-.06,.73)]:
            tube(car,(x1,side*(.34 if z1<.6 else .30),z1),(x2,side*(.34 if z2<.6 else .30),z2),.013,c,12)
        tube(car,(-.71,side*.431,.415),(.70,side*.42,.405),.008,chrome,12)
        for xx in (-.42,.24):
            tube(car,(xx,side*.441,.19),(xx,side*.441,.40),.005,'#28323a',8)
        for xx in (-.28,.36):box(car,(xx,side*.447,.365),(.13,.016,.025),chrome,.5)
        sphere(car,(.38,side*.405,.52),(.09,.06,.047),c,24,.6)
        box(car,(.385,side*.455,.525),(.075,.012,.045),chrome,.5)
        # Wheel arches, low profile tires, alloy rims, hubs and radial spokes.
        for xx in (-.64,.64):
            cylinder(car,(xx,side*.38,.18),.183,.19,rubber,48,axis=(0,1,0))
            cylinder(car,(xx,side*.474,.18),.135,.018,'#35404a',48,axis=(0,1,0))
            cylinder(car,(xx,side*.486,.18),.121,.013,chrome,48,axis=(0,1,0))
            cylinder(car,(xx,side*.495,.18),.100,.010,'#303942',40,axis=(0,1,0))
            for j in range(5):
                a=j*math.tau/5+.2
                tube(car,(xx,side*.504,.18),(xx+.105*math.cos(a),side*.504,.18+.105*math.sin(a)),.013,chrome,12)
            cylinder(car,(xx,side*.51,.18),.035,.02,chrome,32,axis=(0,1,0))
        # LED lamps with dark housings and separate light strips.
        box(car,(.936,side*.245,.305),(.08,.25,.065),'#34434e',.3)
        box(car,(.976,side*.245,.315),(.025,.205,.025),'#f1f5ff',.75)
        box(car,(-.978,side*.247,.35),(.07,.24,.085),'#6d1b26',.5)
        box(car,(-1.017,side*.247,.357),(.015,.20,.031),'#ff575a',.55)
    box(car,(1.015,0,.255),(.035,.29,.085),'#252c31')
    for yy in (-.1,-.05,0,.05,.1):box(car,(1.036,yy,.255),(.012,.012,.07),chrome,.45)
    box(car,(-1.025,0,.265),(.02,.24,.085),'#eef0e7')
    for yy in (-.25,.25):cylinder(car,(-1.00,yy,.15),.036,.12,'#7c8992',24,axis=(1,0,0))
    # Subtle roof rails on the white touring model.
    if index==1:
        for yy in (-.22,.22):tube(car,(-.26,yy,.78),(.13,yy,.78),.015,chrome,16)
    return car

def sign3d(parent,label,pos,size=.18,color='#f4eadd',angle=180):
    src=vtk.vtkVectorText();src.SetText(label);src.Update();bounds=src.GetOutput().GetBounds()
    a=actor(src,color,shiny=0);a.SetScale(size,size,size);a.SetOrientation(90,0,angle)
    # Local text x axis rotates along the storefront.
    t=math.radians(angle);center=(bounds[0]+bounds[1])*size/2
    a.SetPosition(pos[0]-center*math.cos(t),pos[1]-center*math.sin(t),pos[2]);a.GetProperty().LightingOff();return add_actor(parent,a)

def make_city(r,lamps=None):
    box(r,(16,H/2,-.28),(96,H+40,.25),'#748a6e')
    box(r,(16,10,-.13),(38,26,.25),'#77996f')
    # Soft distant skyline beyond the playable district, no simulation cost.
    distant=random.Random(113)
    for x,y in [(x,-9) for x in range(-10,47,5)]+[(x,H+8) for x in range(-10,47,5)]+[(-11,y) for y in range(-4,47,5)]+[(60,y) for y in range(-4,47,5)]:
        h=distant.uniform(4,10);w=distant.uniform(2.3,4.0);d=distant.uniform(2.5,4.1)
        c=distant.choice(['#8d9fa8','#a1b0b4','#94a5a7','#b1b7b3'])
        box(r,(x,y,h/2-.1),(w,d,h),c)
        box(r,(x,y,h-.02),(w+.08,d+.08,.18),'#7a8d95')
        for z in range(1,int(h),2):
            for yy in (y-d/2-.015,y+d/2+.015):box(r,(x,yy,z),(w*.76,.025,.52),'#748c9b')
            for xx in (x-w/2-.015,x+w/2+.015):box(r,(xx,y,z),(.025,d*.76,.52),'#748c9b')

    box(r,(16,9.5,.005),(32,4.2,.045),'#b6bbb9');box(r,(16,9.5,.032),(32,3.0,.035),'#35414a')
    for x in (9.5,20):
        for y,l in ((3.5,7),(15.8,8.4)):
            box(r,(x,y,.01),(2.4,l,.04),'#a5a59d');box(r,(x,y,.032),(1.6,l,.034),'#35414a')
    for x in range(1,32,2):box(r,(x,9.5,.057),(.87,.045,.009),'#d4bb77')
    for x in (9.5,20):
        for y in range(1,20,2):
            if 7<y<12:continue
            box(r,(x,y,.057),(.045,.8,.008),'#d4bb77')
        for i in range(7):box(r,(x-.7+i*.21,8.0,.06),(.11,.63,.012),'#e8e2cf')
    for y in (7.45,11.55):
        for x in range(32):
            box(r,(x+.5,y,.055),(.97,.48,.075),'#d4d1c7' if x%2 else '#c7c8bf')
        box(r,(16,y+(.28 if y<9 else -.28),.09),(32,.12,.10),'#e1dfd3')
    for y in (8.06,10.94):box(r,(16,y,.052),(31.8,.038,.008),'#cfd5d2')
    # Parking lay-bys and painted stall boundaries, away from mission checkpoints.
    for x,y,_ in CARS:
        box(r,(x,y,.005),(2.55,1.18,.048),'#626b70')
        for xx in (x-1.25,x+1.25):box(r,(xx,y,.041),(.035,1.16,.012),'#e0e1d7')
        for yy in (y-.57,y+.57):box(r,(x,yy,.041),(2.5,.035,.012),'#e0e1d7')
    # Wide zebra crossings and separate curb ramps.
    for x in (9.5,20):
        for i in range(8):
            box(r,(x-.8+i*.22,10.55,.064),(.12,.58,.009),'#f1efe5')

    # Apartment: detailed cutaway interior.
    box(r,(4.5,4,.035),(7,6,.08),'#b78f66')
    for i in range(14):
        for j in range(3):box(r,(1.25+i*.5,2+j*2,.08),(.485,1.98,.025),'#b6926d' if (i+j)%3 else '#c39e78')
    box(r,(4.05,4.1,.105),(2.65,2.4,.022),'#52766d');box(r,(4.05,4.1,.119),(2.41,2.16,.012),'#698e7c')
    for x1,y1,x2,y2 in APT_WALLS:
        box(r,((x1+x2)/2,(y1+y2)/2,.43),(x2-x1,y2-y1,.86),'#d9d0bf');box(r,((x1+x2)/2,(y1+y2)/2,.88),(x2-x1+.03,y2-y1+.03,.06),'#a8a09a')
    box(r,(2.5,1.95,.22),(2,.85,.4),'#6c4936');box(r,(2.5,1.95,.46),(1.95,.83,.18),'#f1e9dc');box(r,(2.84,1.95,.57),(1.23,.81,.05),'#527d98');sphere(r,(1.77,1.95,.57),(.24,.29,.084),'#f7f3e7',32)
    box(r,(6.6,4.6,.24),(1.5,.83,.45),'#416c68');sphere(r,(6.6,4.28,.52),(.76,.17,.24),'#4f8379',32)
    for x in (5.95,7.25):sphere(r,(x,4.6,.41),(.13,.45,.19),'#537a72',32)
    box(r,(6.6,1.8,.42),(1.55,.6,.83),'#80614d');box(r,(6.6,1.8,.86),(1.6,.65,.06),'#b18c68');box(r,(6.6,1.8,1.1),(.7,.05,.43),'#252d36')
    buildings=[]
    for i,(x1,y1,x2,y2) in enumerate(BUILDINGS+[(28,18,31.5,19.6)]):
        b=group(r);h=[3.8,5.8,3.6,5.0,3.4,2.2][i];cx,cy=(x1+x2)/2,(y1+y2)/2;w,d=x2-x1,y2-y1
        c=['#e1c8ad','#94afbd','#d4b49b','#9cb2ba','#d3c9b8','#75a39a'][i]
        box(b,(cx,cy,h/2),(w,d,h),c);box(b,(cx,cy,h+.085),(w+.2,d+.2,.17),'#4b5960');box(b,(cx,cy,h+.35),(1.3,.9,.43),'#848f92')
        for f in range(int(h)):
            z=f+.63
            for k in range(int(w)):
                x=x1+.53+k
                for y in (y1-.018,y2+.018):
                    box(b,(x,y,z),(.66,.04,.64),'#a8b5b7');box(b,(x,y+(-.028 if y<cy else .028),z),(.56,.021,.55),'#405f73',.65)
                    box(b,(x,y+(-.045 if y<cy else .045),z),(.026,.015,.55),'#d2d4cd')
            for k in range(int(d)):
                y=y1+.53+k
                for x in (x1-.02,x2+.02):
                    box(b,(x,y,z),(.04,.66,.64),'#aeb9b8');box(b,(x+(-.029 if x<cx else .029),y,z),(.023,.54,.53),'#3a586d',.5)
            box(b,(cx,cy,f+1.0),(w+.06,d+.06,.05),'#90999b')
        for y in (y1-.06,y2+.06):box(b,(cx,y,.75),(.9,.12,1.5),'#2e4a54')
        # Architectural accents: contrasting stone plinth, roof parapets,
        # vertical pilasters and street-facing shopfronts.
        box(b,(cx,cy,.15),(w+.09,d+.09,.3),'#66777c')
        for xx in (x1+.12,x2-.12):
            for yy in (y1-.05,y2+.05):box(b,(xx,yy,h*.52),(.21,.13,h-.18),'#ece1d0')
        for yy in (y1+.11,y2-.11):box(b,(cx,yy,h+.20),(w,.18,.28),'#71838b')
        for xx in (x1+.10,x2-.10):box(b,(xx,cy,h+.20),(.18,d,.28),'#71838b')
        if i<5:
            # Shop front faces the central boulevard.
            face=y2 if cy<9.5 else y1;sign=1 if cy<9.5 else -1
            label=['HORIZON CAFE','METRO HOTEL','CITY MARKET','NOVA MOTORS','PARK RESIDENCE'][i]
            accent=['#1e746e','#334d72','#ba7045','#275a76','#55765e'][i]
            box(b,(cx,face+sign*.10,1.27),(w-.45,.15,.40),accent)
            sign3d(b,label,(cx,face+sign*.18,1.18),.18,angle=180 if sign>0 else 0)
            for xx in (cx-1.4,cx+1.4):
                box(b,(xx,face+sign*.035,.70),(1.05,.095,.93),'#294b59',.6)
                for zz in (.40,.88):box(b,(xx,face+sign*.10,zz),(1.03,.025,.026),'#d1d9d8')
            if i in (0,2):
                for j in range(12):box(b,(cx-1.65+j*.30,face+sign*.20,1.54),(.29,.40,.09),accent if j%2 else '#f3e6cc')
        buildings.append(((x1,y1,x2,y2),b))
    buildings.append((CENTRE_BOUNDS,centre_building(r)))
    rng=random.Random(31)
    for x,y in [(1,9),(2,17),(4,18),(6,17),(11.5,6),(18,6),(22,6),(28,6),(31,2),(31,5),(1,17),(14,18),(17,18),(23,18),(26,18),(31.2,12)]:
        cylinder(r,(x,y,.58),.075,1.16,'#795d43',24)
        for j in range(5):
            t=j*math.tau/5
            tube(r,(x,y,.81),(x+.25*math.cos(t),y+.25*math.sin(t),1.37),.028,'#6b503a',12)
        # Hundreds of individual leaf blades combined into three meshes per tree.
        # No extra collision or simulation entities are added.
        for color in ('#365b30','#52743b','#789451'):
            verts=[];faces=[]
            for k in range(270):
                a=rng.uniform(0,math.tau);v=rng.uniform(-1,1);rad=rng.uniform(.63,1)**.5
                rr=math.sqrt(1-v*v)*rad;px=x+.57*rr*math.cos(a);py=y+.52*rr*math.sin(a);pz=1.55+.67*v*rad
                t=rng.uniform(0,math.tau);length=rng.uniform(.07,.14);wid=length*.48;dz=rng.uniform(-.055,.055)
                u=(math.cos(t)*length,math.sin(t)*length,dz);w=(-math.sin(t)*wid,math.cos(t)*wid,rng.uniform(-.04,.04));idx=len(verts)
                verts.extend([(px-u[0],py-u[1],pz-u[2]),(px+w[0],py+w[1],pz+w[2]),(px+u[0],py+u[1],pz+u[2]),(px-w[0],py-w[1],pz-w[2]),(px,py,pz+.022)])
                faces.extend([(idx,idx+1,idx+4),(idx+1,idx+2,idx+4),(idx+2,idx+3,idx+4),(idx+3,idx,idx+4)])
            mesh(r,verts,faces,color,.05,False)
    for x in (3,7,13,17,23,28):
        add_streetlamp(r,lamps,x,11.4,2.2)
    # landscaped plaza with stone fountain, pool, jets and low ornamental planting.
    px,py=PLAZA
    cylinder(r,(px,py,.055),.94,.11,'#c6c2af',64)
    cylinder(r,(px,py,.16),.74,.23,'#e6dfcf',64)
    cylinder(r,(px,py,.286),.63,.035,'#4b9db5',64).GetProperty().SetSpecular(.7)
    cylinder(r,(px,py,.44),.11,.34,'#d8d1bf',32)
    sphere(r,(px,py,.67),(.13,.13,.13),'#e6e0d1',32)
    for j in range(8):
        a=j*math.tau/8; prev=(px,py,.69)
        for k in range(1,8):
            t=k/7;pt=(px+.53*t*math.cos(a),py+.53*t*math.sin(a),.69+.28*math.sin(math.pi*t)-.39*t)
            tube(r,prev,pt,.012,'#a3e1ed',8);prev=pt
    # Low planter beds, flowers, decorative benches, and park edging.
    for x,y in [(1.3,11.0),(11,1.6),(19,2),(30.5,14.5),(14,19),(25,19)]:
        box(r,(x,y,.095),(.92,.62,.19),'#d4c5ae')
        box(r,(x,y,.197),(.81,.51,.035),'#544d3a')
        for i in range(5):
            xx=x-.32+i*.16;yy=y+(.12 if i%2 else -.10)
            sphere(r,(xx,yy,.29),(.115,.115,.13),'#4b8354',16)
            sphere(r,(xx,yy,.39),(.075,.075,.075),['#e9a05b','#d86e88','#f3d477'][i%3],16)
    for x,y in [(2,6.2),(7,17.2),(19,6.0),(23,17.1)]:
        for dx in (-.38,.38):box(r,(x+dx,y,.19),(.07,.27,.38),'#434f54')
        for j in range(3):box(r,(x,y-.12+j*.11,.40),(.95,.095,.06),'#b4855a')
        for j in range(2):box(r,(x,y+.16,.57+j*.12),(.95,.055,.095),'#b4855a')
    for i,(x,y,c) in enumerate(CARS):make_car(r,x,y,c,i)
    buildings.extend(build_district(r,lamps))
    from spy_graphics import render_district
    buildings.extend(render_district(r,lamps))
    return buildings

def driving_school(r,lamps=None):
    # Campus is separated from city by an entrance transition. All solid course
    # boundaries and cones share their coordinates with the simulation.
    box(r,(43,11,.015),(18,12,.075),'#505d63')
    box(r,(51.93,11,.37),(.14,12,.74),'#c5c9c7')
    # Open-looking pedestrian portal at the existing interaction point.
    # The world boundary remains solid: F transitions back to the city.
    for low,high in ((5,8.2),(10.8,17)):
        box(r,(34.07,(low+high)/2,.37),(.14,high-low,.74),'#c5c9c7')
    for y in (8.2,10.8):
        box(r,(34.08,y,1.15),(.24,.24,2.3),'#317e65')
        box(r,(34.08,y,2.32),(.33,.33,.12),'#a3e6ae')
    box(r,(34.08,9.5,2.24),(.28,2.85,.48),'#205a49')
    sign3d(r,'EXIT',(34.25,9.5,2.10),.34,'#dcffdd',90)
    sign3d(r,'EXIT',(33.91,9.5,2.10),.34,'#dcffdd',270)
    box(r,(34.65,9.5,.063),(1.10,2.35,.012),'#427f65')
    for y in (8.44,10.56):box(r,(34.72,y,.073),(1.22,.075,.012),'#bce8ba')
    for y in (9.18,9.82):tube(r,(35.04,y,.075),(34.45,9.5,.075),.035,'#dcffdd',12)
    for y in (5.07,16.93):box(r,(43,y,.37),(18,.14,.74),'#c5c9c7')
    box(r,(43,3.9,1.15),(10,1.9,2.3),'#d3dedc');box(r,(43,3.9,2.39),(10.3,2.1,.18),'#344c58')
    for x in (39,41,43,45,47):box(r,(x,4.88,1.14),(1.4,.04,1.03),'#36566a',.5)
    sign3d(r,'HORIZON DRIVING ACADEMY',(43,4.92,1.96),.24,'#25474d',180)
    # Street-side entrance kiosk: no blocking geometry on the original route.
    sign3d(r,'DRIVING SCHOOL  >',(31.8,8.15,1.85),.19,'#f7e2a0',90)
    for y in (7.7,11.25,11.65,15):
        box(r,(43.5,y,.061),(10,.045,.008),'#d2c5a0')
    for x,y in CONES:
        box(r,(x,y,.075),(.29,.29,.065),'#30353b')
        c=vtk.vtkConeSource();c.SetRadius(.135);c.SetHeight(.43);c.SetResolution(32);c.SetDirection(0,0,1)
        add_actor(r,actor(c,'#f08a39',(x,y,.30)))
        cylinder(r,(x,y,.25),.102,.045,'#f2eee5',24)
    for x,y in GATES:
        for dx in (-.65,.65):box(r,(x+dx,y,.062),(.06,.55,.012),'#edce75')
    x,y=PARK
    for yy in (y-.86,y+.86):box(r,(x,yy,.064),(2.65,.07,.013),'#e9f1ed')
    for xx in (x-1.32,x+1.32):box(r,(xx,y,.064),(.07,1.72,.013),'#e9f1ed')
    box(r,(x,y,.059),(2.55,1.61,.009),'#537365')
    for x in (36,50):
        for y in (6,16):
            add_streetlamp(r,lamps,x,y,2.7,0,.38 if y==6 else -.38)
    return make_car(r,*START,'#2e90a8',0)

class Scene:
    def __init__(self,window,game,quality="balanced"):
        self.window=window;self.r=vtk.vtkRenderer();window.AddRenderer(self.r);self.r.SetBackground(*rgb('#8db1c4'));self.r.SetBackground2(*rgb('#d5e1e5'));self.r.GradientBackgroundOn();self.r.AutomaticLightCreationOff();self.r.SetEnvironmentTexture(sky_environment(),False);self.r.UseImageBasedLightingOn();self.r.SetEnvironmentUp(0,0,1);self.r.SetEnvironmentRight(1,0,0);self.r.UseFXAAOff()
        if quality=='ultra':
            self.r.SetUseSSAO(True);self.r.SetSSAORadius(.38);self.r.SetSSAOBias(.025);self.r.SetSSAOKernelSize(32);self.r.SetSSAOBlur(True)
        base_lights=[]
        for pos,col,intensity in [((-15,-20,30),'#fff0d5',1.4),((30,12,15),'#d0e5ff',.30),((0,40,10),'#d4ded6',.12)]:
            l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(12,10,0);l.SetColor(*rgb(col));l.SetIntensity(intensity);self.r.AddLight(l);base_lights.append(l)
        self.streetlamps=[];self.buildings=make_city(self.r,self.streetlamps);self.school_car=driving_school(self.r,self.streetlamps);self.environment=EnvironmentLighting(self.r,self.streetlamps,base_lights);self.instructor=Character(self.r,'civilian','#d3a14f',res=32);self.instructor.pose(*INSTRUCTOR,0,0,False);self.player=Character(self.r);self.npcs=[Character(self.r,a.kind,a.color,skin='#b78a70' if i%2 else '#d5ab8c',res=32) for i,a in enumerate(game.agents)]
        self.apartment_resident=Character(self.r,'civilian','#b99475',res=32);self.apartment_resident.pose(*indoor.APARTMENT_RESIDENT,math.pi,0,False)
        # Door labels and ground pads mark every enterable street building.
        for key,room in indoor.ROOMS.items():
            if key=='intercity_train':continue
            x,y=room.approach;box(self.r,(x,y,.085),(.80,.80,.025),'#43a9ac')
            if key not in __import__('district').SPECS and key not in __import__('spy').BUILDINGS and key!='central_station':sign3d(self.r,'ENTER',(room.door[0],room.door[1]+(.11 if room.facing>0 else -.11),1.62 if key!='academy' else 1.42),.15,'#baf1ea',180 if room.facing>0 else 0)
        self.traffic_models=[make_car(self.r,c.x,c.y,c.color,0) for c in game.traffic]
        for a in self.traffic_models:a.SetVisibility(False)
        from pursuit import START as CHASE_START,POLICE_START
        self.chase_car=make_car(self.r,*CHASE_START,'#387caa',0);self.police_car=make_car(self.r,*POLICE_START,'#e7e9ee',0)
        self.police_lamps=[]
        for yy,col in ((-.19,'#fc303f'),(.19,'#329cff')):
            lamp=box(self.police_car,(0,yy,.83),(.25,.33,.12),col);lamp.GetProperty().LightingOff();self.police_lamps.append(lamp)
        self.chase_car.SetVisibility(False);self.police_car.SetVisibility(False)
        # Dispatch shares the existing safehouse, keeping old saves valid.
        self.dispatch_sign=sign3d(self.r,'COURIER DISPATCH',(29.75,17.83,2.0),.12,'#ffe6a3',0)
        props=self.r.GetViewProps();props.InitTraversal();self.outdoor_props=[props.GetNextProp() for _ in range(props.GetNumberOfItems())]
        self.outdoor_props=[a for a in self.outdoor_props if a not in (self.player.root,self.player.shadow)]
        self.active_room=None;self.room_scene=None;self.room_npcs=[];self.room_map=[]
        self.mark=group(self.r);s=vtk.vtkRegularPolygonSource();s.SetNumberOfSides(64);s.SetRadius(.46);s.SetNormal(0,0,1);s.GeneratePolygonOff();m=vtk.vtkPolyDataMapper();m.SetInputConnection(s.GetOutputPort());a=vtk.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(*rgb('#f6ce58'));a.GetProperty().SetLineWidth(5);a.GetProperty().LightingOff();self.mark.AddPart(a);self.marker_ring=a
        self.beacon=cylinder(self.mark,(0,0,.6),.12,1.2,'#f6ce58',32);self.beacon.GetProperty().SetOpacity(.22);self.beacon.GetProperty().LightingOff()
        # Minimap overlay (north-up world coordinates), independent of perspective camera.
        self.map_r=vtk.vtkRenderer();self.map_r.SetViewport(.780,.745,.976,.957);self.map_r.SetBackground(*rgb('#1e303d'));self.map_r.SetLayer(1);window.SetNumberOfLayers(2);window.AddRenderer(self.map_r);self.map_r.InteractiveOff();self.map_r.SetPreserveColorBuffer(False)
        def mapbox(x,y,w,h,c,z=.10):
            a=box(self.map_r,(x,y,z),(w,h,.04),c);a.GetProperty().LightingOff();return a
        mapbox(W/2,H/2,W,H,'#58716a',0);mapbox(16,9.5,32,3.4,'#263743',.05);mapbox(9.5,10,1.6,20,'#263743',.06);mapbox(20,10,1.6,20,'#263743',.06)
        for x,y,w,d in ROADS:mapbox(x,y,w,d,'#263743',.05)
        for x1,y1,x2,y2 in BOUNDS+[CENTRE_BOUNDS]+BUILDINGS+APT_WALLS+[(28,18,31.5,19.6)]:mapbox((x1+x2)/2,(y1+y2)/2,x2-x1,y2-y1,'#a4b1af')
        from spy import ROADS as RIDGE_ROADS, SOLIDS as RIDGE_SOLIDS, AWAY_AREA
        rx1,ry1,rx2,ry2=AWAY_AREA;mapbox((rx1+rx2)/2,(ry1+ry2)/2,rx2-rx1,ry2-ry1,'#58716a',0);mapbox(16,64,32,8,'#58716a',0)
        for a,b in RIDGE_ROADS:
            m=mapbox((a[0]+b[0])/2,(a[1]+b[1])/2,math.dist(a,b)+.1,2.65,'#263743',.05);m.SetOrientation(0,0,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
        for x1,y1,x2,y2 in RIDGE_SOLIDS:mapbox((x1+x2)/2,(y1+y2)/2,x2-x1,y2-y1,'#a4b1af')
        mapbox(43,11,18,12,'#455862',0)
        for x,y in CONES:mapbox(x,y,.25,.25,'#e59c55',.20)
        for x,y in GATES:mapbox(x,y,.30,.30,'#a5b8ae',.15)
        mapbox(*PARK,2.65,1.72,'#6fa995',.12)
        mapbox(*EXIT_GATE,.5,2.6,'#75e5a0',.25)
        for key,room in indoor.ROOMS.items():
            if key!='intercity_train':mapbox(*room.approach,.50,.50,'#48c8ca',.25)
        self.traffic_map=[mapbox(c.x,c.y,1.8,.75,'#9cc5e2',.26) for c in game.traffic]
        for a in self.traffic_map:a.SetVisibility(False)
        self.chase_dot=mapbox(*CHASE_START,1.8,.75,'#51c8f1',.31);self.police_dot=mapbox(*POLICE_START,1.8,.75,'#ff4557',.32)
        self.chase_dot.SetVisibility(False);self.police_dot.SetVisibility(False)
        self.map_pickup=sphere(self.map_r,(0,0,.32),(.22,.22,.07),'#65e7f2',16);self.map_pickup.GetProperty().LightingOff();self.map_pickup.SetVisibility(False)
        hx,hy=indoor.ROOMS['hospital'].approach
        self.hospital_map=group(self.map_r)
        for ww,dd in ((2.5,.9),(.9,2.5)):
            a=box(self.hospital_map,(hx,hy,.43),(ww,dd,.10),'#ff3649');a.GetProperty().LightingOff()
        self.hospital_world=group(self.r)
        for ww,dd in ((.95,.27),(.27,.95)):
            a=box(self.hospital_world,(hx,hy,.10),(ww,dd,.06),'#f83f51');a.GetProperty().LightingOff()
        a=cylinder(self.hospital_world,(hx,hy,.9),.13,1.65,'#f83f51',24);a.GetProperty().LightingOff();a.GetProperty().SetOpacity(.4)
        self.ghost_dots=[sphere(self.map_r,(0,0,.44),(.28,.28,.07),'#d98bff',16) for _ in range(4)]
        self.weapon_dots={key:sphere(self.map_r,(0,0,.38),(.65,.65,.08),'#48e9e8',16) for key in __import__('combat').LOCATIONS}
        for a in self.ghost_dots+list(self.weapon_dots.values()):a.GetProperty().LightingOff();a.SetVisibility(False)
        self.map_player=sphere(self.map_r,(0,0,.3),(.65,.65,.08),'#ffffff',16);self.map_target=sphere(self.map_r,(0,0,.3),(.65,.65,.08),'#f6ce58',16)
        for x1,y1,x2,y2 in CAR_WALLS:mapbox((x1+x2)/2,(y1+y2)/2,x2-x1,y2-y1,'#b6a36f',.20)
        for x1,y1,x2,y2 in SCENERY:mapbox((x1+x2)/2,(y1+y2)/2,x2-x1,y2-y1,'#70b8c3',.20)
        props=self.map_r.GetViewProps();props.InitTraversal();self.outdoor_map=[props.GetNextProp() for _ in range(props.GetNumberOfItems())]
        self.outdoor_map=[a for a in self.outdoor_map if a not in (self.map_player,self.map_target,self.map_pickup)]
        for a in (self.map_player,self.map_target):a.GetProperty().LightingOff()
        mc=self.map_r.GetActiveCamera();mc.SetPosition(16,10,30);mc.SetFocalPoint(16,10,0);mc.SetViewUp(0,-1,0);mc.ParallelProjectionOn();mc.SetParallelScale(13);mc.SetClippingRange(1,100)
        from hud import HUD
        self.ui=HUD(window);self.hunt_fx=HuntFX(self.r)
        from navigation import GPS
        from navigation_graphics import RouteVisual
        self.gps=GPS();self.route_visual=RouteVisual(self.r,self.map_r);self.weapon_menu=False
        from combat_graphics import CombatFX
        self.combat_fx=CombatFX(self.r)
        from mansion_graphics import MansionFX
        self.mansion_fx=MansionFX(self.r,self.map_r)
        from invasion_graphics import InvasionFX
        self.invasion_fx=InvasionFX(self.r,self.map_r)
        self.angle=game.facing if game.room else math.pi/2;self.paused=False;self.journal_open=False;self.cam=self.r.GetActiveCamera();self.cam.SetViewUp(0,0,1);self.cam.SetViewAngle(49);self.cam.SetClippingRange(.08,100)
    def switch_room(self,g):
        if self.active_room==g.room:return
        if self.room_scene:self.r.RemoveActor(self.room_scene)
        for n in self.room_npcs:self.r.RemoveActor(n.root);self.r.RemoveActor(n.shadow)
        for a in self.room_map:self.map_r.RemoveActor(a)
        self.room_scene=None;self.room_npcs=[];self.room_map=[];self.active_room=g.room
        for a in self.outdoor_props+self.outdoor_map:a.SetVisibility(not g.room)
        if not g.room:return
        room=indoor.ROOMS[g.room];self.room_scene,self.room_portal,self.room_high=build_room(self.r,g.room)
        self.reactor_cover=None;self.mission_parcel=None
        if g.room=='voss_lab':
            self.reactor_cover=group(self.room_scene);box(self.reactor_cover,(9.5,3.3,1.11),(2.24,1.84,2.22),'#303f48');sign3d(self.reactor_cover,'CLASSIFIED',(9.5,4.25,1.25),.17,'#e9bf65',180)
        if g.room=='ridge_research':
            self.mission_parcel=group(self.room_scene);box(self.mission_parcel,(9.2,4.2,1.02),(.85,.62,.35),'#bca477');box(self.mission_parcel,(9.2,4.2,1.205),(.10,.62,.018),'#f2dfad');box(self.mission_parcel,(9.4,4.2,1.21),(.19,.26,.018),'#eae7d8')
        self.room_npcs=[Character(self.r,'civilian',p.color,skin='#b78a70' if i%2 else '#d5ab8c',res=32) for i,p in enumerate(g.people)]
        from invasion_graphics import dress_ally
        for person,model in zip(g.people,self.room_npcs):dress_ally(model,person.role)
        def mb(x,y,w,h,c,z):
            a=box(self.map_r,(x,y,z),(w,h,.04),c);a.GetProperty().LightingOff();self.room_map.append(a)
        mb(room.width/2,room.depth/2,room.width,room.depth,'#516c6d',0)
        for _,x,y,w,h in room.furniture:mb(x,y,w,h,'#a7b5ae',.12)
        if g.room!='intercity_train':mb(*room.exit,1.2,.65,'#75e5a0',.23)
    def draw(self,g,status=''):
        self.switch_room(g)
        self.hunt_fx.update(g)
        self.combat_fx.update(g)
        self.mansion_fx.update(g)
        self.invasion_fx.update(g)
        haunted=g.horror_active and g.horror.ghost is not None or g.room=="voss_mansion_vault" and g.mansion.completed
        daylight=self.environment.update(g.x,g.y,indoor=bool(g.room),haunted=haunted)
        v=g.driving
        for c,a,m in zip(g.traffic,self.traffic_models,self.traffic_map):
            visible=g.courier_active and not g.room and c.active
            a.SetVisibility(visible);m.SetVisibility(visible)
            a.SetPosition(c.x,c.y,.075);a.SetOrientation(0,0,math.degrees(c.heading));m.SetPosition(c.x,c.y,.26)
        self.dispatch_sign.SetVisibility(g.courier_active and not g.room)
        self.school_car.SetPosition(v.x,v.y,.035);self.school_car.SetOrientation(0,0,math.degrees(v.heading))
        c=g.spy.pursuit;chase=g.chase_active and not g.room and g.in_ridgeview;driving=g.chase_driving or v.in_car
        for car,actor,dot,visible in ((c.car,self.chase_car,self.chase_dot,chase),(c.police,self.police_car,self.police_dot,chase and c.in_car and not c.cleared)):
            actor.SetVisibility(visible);dot.SetVisibility(visible);actor.SetPosition(car.x,car.y,.035);actor.SetOrientation(0,0,math.degrees(car.heading));dot.SetPosition(car.x,car.y,.32);dot.SetOrientation(0,0,math.degrees(car.heading))
        for i,lamp in enumerate(self.police_lamps):lamp.GetProperty().SetColor(*rgb(('#ff394a' if i==0 else '#39a2ff') if int(g.elapsed*7)%2==i else '#39434c'))
        if g.room=='voss_lab' and self.reactor_cover:self.reactor_cover.SetVisibility(g.spy.stage<7)
        if g.room=='ridge_research' and self.mission_parcel:self.mission_parcel.SetVisibility(g.spy.stage==4)
        self.player.root.SetVisibility(not driving);self.player.shadow.SetVisibility(not driving)
        self.player.pose(g.x,g.y,g.facing,g.elapsed*11,g.moving and not self.paused)
        from mansion_graphics import pose_player
        pose_player(self.player,g)
        for i,(a,n) in enumerate(zip(g.agents,self.npcs)):n.pose(a.x,a.y,a.facing,g.elapsed*8+i,a.moving and not self.paused)
        fx,fy=math.cos(self.angle),math.sin(self.angle);distance=5.8 if g.chase_driving else 5.1 if v.in_car else 4.4;cx,cy=g.x-distance*fx,g.y-distance*fy
        for i,(p,n) in enumerate(zip(g.people,self.room_npcs)):n.pose(p.x,p.y,p.facing,g.elapsed*(18 if getattr(p,'panicked',False) else 8)+i,p.moving and not self.paused)
        for (x1,y1,x2,y2),a in self.buildings:
            obstruct=any(x1-.15<cx+(g.x-cx)*t<x2+.15 and y1-.15<cy+(g.y-cy)*t<y2+.15 for t in [i/20 for i in range(21)])
            a.SetVisibility(not g.room and not obstruct)
        if g.room:
            # VTK assembly rendering may ignore nested assembly visibility;
            # set the individual parts as well.
            def show_parts(a,visible):
                a.SetVisibility(visible)
                if isinstance(a,vtk.vtkAssembly):
                    parts=a.GetParts();parts.InitTraversal()
                    for _ in range(parts.GetNumberOfItems()):show_parts(parts.GetNextProp3D(),visible)
            if g.room=='voss_lab' and self.reactor_cover:show_parts(self.reactor_cover,g.spy.stage<7)
            if g.room=='ridge_research' and self.mission_parcel:show_parts(self.mission_parcel,g.spy.stage==4)
            room=indoor.ROOMS[g.room]
            show_parts(self.room_portal,cy<room.depth-.8 and g.room!='intercity_train')
            for side,wall in self.room_high:show_parts(wall,(cy>.45 if side=='back' else cx>.45 if side=='left' else cx<room.width-.45))
        shake=g.horror.damage_flash*.13 if g.horror_active and not self.paused else 0.
        self.cam.SetPosition(cx+shake*math.sin(g.elapsed*53),cy+shake*math.cos(g.elapsed*47),3.7 if driving else 3.6 if g.room else 2.9);self.cam.SetFocalPoint(g.x+fx*2.0,g.y+fy*2.0,.75 if driving else .95)
        self.mark.SetVisibility(g.target is not None)
        if g.target is not None:self.mark.SetPosition(*g.target,.075)
        marker_color='#f6ce58' if g.chase_active else '#ff3649' if g.needs_hospital else '#48e9e8' if g.weapon_destination and not g.horror.enemies else '#75e5a0' if (g.room and g.target==g.room_exit) or (v.stage==4 and v.campus and not v.in_car) else '#b49aff' if g.hunt_active and g.active_hunt.ghost else '#f6ce58'
        for prop in (self.marker_ring,self.beacon,self.map_target):prop.GetProperty().SetColor(*rgb(marker_color))
        mc=self.map_r.GetActiveCamera();mx,my,scale=(room.width/2,room.depth/2,max(room.depth/2,room.width/2/(max(1,self.window.GetSize()[0])/max(1,self.window.GetSize()[1])*.196/.212))+1.2) if g.room else (43,11,8) if v.campus else (g.x,g.y,12) if g.chase_driving else (128,18,36) if g.in_ridgeview else (W/2,34,36)
        mc.SetPosition(mx,my,30);mc.SetFocalPoint(mx,my,0);mc.SetParallelScale(scale)
        self.hospital_map.SetVisibility(not g.room and not v.campus and not g.in_ridgeview)
        self.hospital_world.SetVisibility(not g.room and not v.campus and not g.in_ridgeview)
        enemies=g.horror.enemies if g.horror_active and g.room else []
        for i,a in enumerate(self.ghost_dots):
            a.SetVisibility(i<len(enemies))
            if i<len(enemies):a.SetPosition(*enemies[i].pos,.44)
        for key,a in self.weapon_dots.items():
            a.SetVisibility(g.horror_active and not g.room and not v.campus and __import__('combat').LOCATIONS[key] not in g.horror.arsenal.owned)
            a.SetPosition(*indoor.ROOMS[key].approach,.38)
        self.map_pickup.SetVisibility(bool(g.weapon_pickup))
        if g.weapon_pickup:self.map_pickup.SetPosition(*g.weapon_pickup,.32)
        self.map_player.SetPosition(g.x,g.y,.3);self.map_target.SetVisibility(g.target is not None)
        if g.target is not None:self.map_target.SetPosition(*g.target,.3)
        route=self.gps.update(g);self.route_visual.update(route,self.gps.kind,g.horror.weapon_path_visible)
        self.ui.update(g,self.angle,status,self.paused,self.gps,self.weapon_menu,self.journal_open,daylight)
        self.window.Render()
    def triangle_count(self):
        total=0
        def count(a):
            if isinstance(a,vtk.vtkAssembly):
                parts=a.GetParts();parts.InitTraversal();return sum(count(parts.GetNextProp3D()) for _ in range(parts.GetNumberOfItems()))
            if not isinstance(a,vtk.vtkActor) or not a.GetMapper():return 0
            a.GetMapper().Update();p=a.GetMapper().GetInput();f=vtk.vtkTriangleFilter();f.SetInputData(p);f.Update();return f.GetOutput().GetNumberOfPolys()
        props=self.r.GetViewProps();props.InitTraversal()
        for _ in range(props.GetNumberOfItems()):total+=count(props.GetNextProp())
        return total
