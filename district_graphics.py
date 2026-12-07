"""Architectural meshes for the expanded district and custom interiors."""
from district import SPECS, TREES, ROADS, CITY_HEIGHT

def build_district(r,lamps=None):
    from graphics import box,group,sign3d,cylinder,sphere
    import interiors as indoor
    from daylight import add_streetlamp
    box(r,(16,40,-.10),(32,CITY_HEIGHT-20,.20),'#829773')
    # Broad 5-metre main boulevard and 3-metre side streets, paved sidewalks.
    for x,y,w,d in ROADS:
        box(r,(x,y,.02),(w,d,.05),'#bdc2ba');box(r,(x,y,.05),(w-.45 if w<5 else w,d-.45 if w>5 else d,.035),'#3c454d')
    for y in (30.5,40,50,59):
        for x in range(1,32,2):box(r,(x,y,.08),(.95,.055,.012),'#d5bc75')
    for x in (10.9,21.3):
        for y in range(22,60,2):
            if any(abs(y-j)<2.4 for j in (30.5,40,50,59)):continue
            box(r,(x,y,.08),(.055,.95,.012),'#d5bc75')
    for y in (28.65,32.35):box(r,(16,y,.08),(31.8,.055,.01),'#d7dedb')
    for x in (10.9,21.3):
        for j in range(8):box(r,(x-.8+j*.22,30.5,.085),(.12,1.3,.012),'#d8ded7')
    buildings=[]
    for key,(bounds,name,accent,h,kind) in SPECS.items():
        x1,y1,x2,y2=bounds;x,y=(x1+x2)/2,(y1+y2)/2;w,d=x2-x1,y2-y1;door=indoor.ROOMS[key];sign=1 if door.facing>0 else -1;face=y2 if sign>0 else y1
        b=group(r);box(b,(x,y,h/2),(w,d,h),'#b7c1bd' if kind=='hospital' else '#b5aba0');box(b,(x,y,h+.11),(w+.18,d+.18,.22),accent)
        box(b,(x,face+sign*.055,.98),(1.35,.12,1.96),'#253e4c',.6)
        box(b,(x,face+sign*.16,2.15),(w-.22,.21,.56),accent);sign3d(b,name.upper(),(x,face+sign*.28,2.04),min(.23,(w-.4)/len(name)*1.15),'#f6f1da',180 if sign>0 else 0)
        for xx in (x1+.36,x2-.36):box(b,(xx,face+sign*.07,h*.50),(.24,.14,h-.15),accent)
        for z in (1.1,3.0,4.1):
            if z+.4>h:continue
            for xx in (x1+.85,x2-.85):
                box(b,(xx,face+sign*.045,z),(.85,.07,.8),'#314e60',.65);box(b,(xx,face+sign*.09,z),(.025,.025,.8),'#b7cfcb')
        for side in (x1-.02,x2+.02):
            for yy in range(int(y1)+1,int(y2)):
                if yy>y2-.35:continue
                box(b,(side,yy,1.45),(.06,.63,.85),'#466373',.5)
        if kind=='hospital':
            box(b,(x,face+sign*.21,3.05),(.72,.12,.21),'#bc3344');box(b,(x,face+sign*.22,3.05),(.21,.13,.72),'#bc3344')
        if kind=='cinema':
            for j in range(9):sphere(b,(x-w*.4+j*w*.1,face+sign*.30,2.47),(.065,.04,.065),'#f0cb85',12).GetProperty().LightingOff()
        buildings.append((bounds,b))
    # Streetlight poles outside road lanes, doors and building footprints.
    for y in (28.9,32.2,38.8,41.4,48.4,51.4,58.2):
        for x in (.8,12.6,22.9,31.2):
            add_streetlamp(r,lamps,x,y,2.7,0,.38 if y in (28.9,38.8,48.4,58.2) else -.38)
    for x,y in TREES:
        cylinder(r,(x,y,.67),.095,1.34,'#765b42',20)
        for j,(dx,dy,dz) in enumerate(((0,0,1.65),(.32,.1,1.55),(-.26,-.15,1.55),(0,.25,1.94))):
            sphere(r,(x+dx,y+dy,dz),(.50,.47,.54),('#46683f','#5c7d4b','#6f8a51')[j%3],24)
    return buildings

def custom_furniture(r,kind,x,y,a,b,accent):
    from graphics import box,sign3d,cylinder
    if kind=='railseat':
        for j in (-1,1):
            xx=x+j*a*.24;box(r,(xx,y,.25),(a*.43,b*.76,.43),'#3b4650');box(r,(xx,y,.50),(a*.44,b*.85,.18),'#3c7191');box(r,(xx,y+b*.29,.86),(a*.44,.18,.80),'#365d7d');box(r,(xx,y+b*.30,1.31),(a*.31,.15,.15),'#c3c9cb')
        return True
    if kind=='reactor':
        from spy_graphics import reactor
        reactor(r,x,y,a,b);return True
    if kind=='operations':
        box(r,(x,y,.52),(a,b,1.04),'#283a49')
        for j in (-1,0,1):
            xx=x+j*a*.29;box(r,(xx,y,1.36),(a*.25,.10,.54),'#172832');box(r,(xx,y+.06,1.36),(a*.22,.018,.46),'#3a879d')
            for k in range(3):box(r,(xx,y+.073,1.23+k*.115),(a*.15,.013,.025),'#a2e7d8').GetProperty().LightingOff()
        return True
    if kind=='screen':
        box(r,(x,y,1.26),(a,b,2.4),'#18222b');box(r,(x,y+b*.53,1.4),(a*.93,.04,1.72),'#75808a');return True
    if kind=='board':box(r,(x,y,1.35),(a,b,1.55),'#345d54');return True
    if kind=='seats':
        for i in range(3):
            xx=x+(i-1)*a/3;box(r,(xx,y,.26),(a*.30,b,.42),'#5e293a');box(r,(xx,y+b*.37,.61),(a*.30,.20,.69),'#793d4e')
        return True
    if kind=='hospitalbed':
        box(r,(x,y,.36),(a,b,.45),'#bacbd0');box(r,(x,y,.64),(a*.96,b*.94,.17),'#f0f1e9');box(r,(x+a*.10,y,.74),(a*.68,b*.90,.09),'#8bb7b5');box(r,(x-a*.34,y,.76),(a*.25,b*.70,.13),'#ffffff')
        for xx in (x-a*.44,x+a*.44):box(r,(xx,y,.72),(.08,b,1.15),'#9fb0b3')
        return True
    return False
