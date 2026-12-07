"""Intercity stations, rolling stock and Ridgeview's diagonal road network."""
import math
from spy import HOME, AWAY, LAB, HOME_BOUNDS, BUILDINGS, ROADS, TREES, AWAY_AREA
from interiors import ROOMS

def render_district(r,lamps):
 from graphics import box,group,sign3d,cylinder,sphere
 from daylight import add_streetlamp
 out=[]
 box(r,(16,64,-.12),(32,8,.22),'#8a9a82');box(r,(16,60.1,.03),(32,2.4,.07),'#414b53')
 x1,y1,x2,y2=AWAY_AREA;box(r,((x1+x2)/2,(y1+y2)/2,-.18),(x2-x1,y2-y1,.32),'#9b9d87')
 def strip(a,b,w,col,z):
  x,y=(a[0]+b[0])/2,(a[1]+b[1])/2;d=math.dist(a,b)
  obj=box(r,(x,y,z),(d+.15,w,.04),col);obj.SetOrientation(0,0,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
 for a,b in ROADS:
  strip(a,b,3.5,'#c6bca7',.035);strip(a,b,2.65,'#49515a',.064)
  d=math.dist(a,b)
  for i in range(1,int(d)):
   t=i/d;x=a[0]+(b[0]-a[0])*t;y=a[1]+(b[1]-a[1])*t;obj=box(r,(x,y,.09),(.42,.045,.012),'#f3d38d');obj.SetOrientation(0,0,math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))
 for x,y in {(a[0],a[1]) for seg in ROADS for a in seg}:
  cylinder(r,(x,y,.065),1.3,.04,'#49515a',32)
 # Circular plaza and landscaping with no solid obstruction at its junction.
 for x,y in TREES:
  cylinder(r,(x,y,.035),.62,.07,'#afbc97',32)
  cylinder(r,(x,y,.39),.065,.78,'#765f45',20);sphere(r,(x,y,1.1),(.45,.45,.56),'#667f55',24)
 for x,y in ((76,12),(82,15),(86,17),(93,16),(99,13),(103,23),(80,24),(26,59.5),(21,65.5),(172,13),(172,19),(164,24.1),(156,24.1),(148,24.1),(140,24.1),(132,22.2),(124,19.2),(116,16.2),(109,13.2),(110.8,20.7),(115.2,22.5)):
  add_streetlamp(r,lamps,x,y,2.8,.20,.25)
 def building(key,bounds,name,accent):
  if key=='voss_mansion':
   from mansion_graphics import estate
   out.append((bounds,estate(r)));return
  x1,y1,x2,y2=bounds;x,y=(x1+x2)/2,(y1+y2)/2;w,d=x2-x1,y2-y1;h=4.5 if key==LAB else 3.2;f=ROOMS[key].facing;sgn=1 if f>0 else -1;face=y2 if sgn>0 else y1
  b=group(r);box(b,(x,y,h/2),(w,d,h),'#d3c5b1');box(b,(x,y,h+.12),(w+.25,d+.25,.24),accent)
  for xx in (x1+.3,x2-.3):box(b,(xx,face+sgn*.055,h/2),(.24,.13,h),accent)
  for z in (1.25,2.45,3.65):
   if z+.5>h:continue
   for xx in (x-2.3,x+2.3):box(b,(xx,face+sgn*.06,z),(1.5,.11,.86),'#426578',.5)
  box(b,(x,face+sgn*.075,.98),(1.55,.15,1.96),'#284354',.5);box(b,(x,face+sgn*.16,2.25),(w-.4,.20,.52),accent);sign3d(b,name.upper(),(x,face+sgn*.28,2.12),min(.25,(w-.4)/len(name)*1.1),'#f6f1da',180 if sgn>0 else 0)
  out.append((bounds,b))
 building(HOME,HOME_BOUNDS,'Central Rail Station','#395b78')
 for key,(bounds,name,accent) in BUILDINGS.items():building(key,bounds,name,accent)
 # Detailed parked railcars beside the two stations.
 for ox,oy in ((11,66.4),(90,33.8)):
  for yy in (-.58,.58):box(r,(ox,oy+yy,.06),(18,.075,.07),'#6c7378',.55)
  for i in range(-8,9):box(r,(ox+i,oy,.035),(.16,1.5,.06),'#8d7964')
  for x in (ox-5.7,ox,ox+5.7):
   box(r,(x,oy,.90),(5.4,1.20,1.48),'#c8d4d8',.35);box(r,(x,oy,1.70),(5.42,1.25,.16),'#506c83');box(r,(x,oy,.36),(5.4,1.22,.23),'#386a91')
   for yy in (-.612,.612):
    for k in (-1.8,-.9,0,.9,1.8):box(r,(x+k,oy+yy,1.20),(.68,.025,.54),'#314e64',.6)
   for xx in (x-1.6,x+1.6):
    for yy in (-.5,.5):cylinder(r,(xx,oy+yy,.24),.22,.16,'#323b41',24,axis=(0,1,0))
 return out

def reactor(r,x,y,a,b):
 from graphics import box,cylinder,sphere,tube
 box(r,(x,y,.18),(a,b,.35),'#485863');cylinder(r,(x,y,.7),.68,1.1,'#5b7384',40)
 for z in (.75,1.65):cylinder(r,(x,y,z),.72,.18,'#b2c1c6',40)
 s=sphere(r,(x,y,1.35),(.48,.48,.68),'#8864e5',40);s.GetProperty().LightingOff()
 for i in range(6):
  ang=i*math.tau/6;xx=x+.78*math.cos(ang);yy=y+.78*math.sin(ang);tube(r,(xx,yy,.45),(xx,yy,1.72),.055,'#99cde0',16)
