"""Level 007: fictional undercover investigation and intercity rail travel."""
from dataclasses import dataclass, field
from pursuit import Pursuit, DEPOT, RIDGE_BOUNDS, GATES, START
import math
from interiors import Room, ROOMS
HOME='central_station'; AWAY='ridge_station'; LAB='voss_lab'; TRAIN='intercity_train'
REWARD=(125,110)
HOME_BOUNDS=(22,61,30,65)
HOME_AREA=(0,60,32,68)
AWAY_AREA=RIDGE_BOUNDS
# A radial plaza and diagonal avenues replace the original rectangular grid.
# Buildings have large setbacks from the avenue and pedestrian paths.
BUILDINGS={
 AWAY:((74,25,81,30),'Ridgeview Station','#536e81'),
 DEPOT:((170,3,178,8),'Helix Research Lab','#527e85'),
 'ridge_archive':((84,3,92,8),'Ridgeview Archive','#708699'),
 'east_cafe':((113,3,121,8),'East Avenue Cafe','#a67650'),
 'east_market':((130,5,139,10),'East Market','#668972'),
 'east_hotel':((147,5,155,10),'East District Hotel','#99866c'),
 'east_gallery':((119,26,127,32),'East Gallery','#718798'),
 'east_office':((143,27,153,33),'East Office Centre','#657d92'),
 'east_service':((165,27,178,33),'East Service Centre','#7a8b86'),
 LAB:((97,3,105,8),'Voss Applied Science','#796d95'),
 'ridge_cafe':((75,4,82,9),'Copper Cafe','#a67650'),
 'ridge_gallery':((99,29,105,33),'Ridgeview Gallery','#6a8190'),
 'ridge_hotel':((83,25,88,30),'Cedar Hotel','#9b8b74'),
 'ridge_market':((92,27,96,32),'Ridge Market','#628b72'),
}
# Road segments from station to plaza and outer boulevard; all share junctions.
ROADS=(((78,23),(78,12)),((78,12),(89,18)),((89,18),(101,11)),((101,11),(101,9)),((89,18),(101,24)),((101,24),(101,27)),((78,23),(89,18)),((78,12),(78,10)),((101,11),(101,24)),((78,23),(78,24)),((88,10),(88,16)),((88,16),(89,18)))
# Connected extension follows the complete checkpoint course.
ROADS+=(((174,9.5),START),)+tuple(zip((START,)+GATES,GATES))
STATION_FURN=(('reception',6,2.2,3.4,.8),('bench',2.3,4.4,2.3,.8),('bench',9.7,4.4,2.3,.8),('bench',2.3,7,2.3,.8),('bench',9.7,7,2.3,.8))
LAB_FURN=(('operations',2.2,3.3,2.1,.9),('reactor',9.5,3.3,2.2,1.8),('desk',6,1.9,2.8,.8),('shelf',2.2,7,2.2,.8),('locker',9.8,7,1.5,.9))
CONSOLE=(3.9,3.3); CORE=(7.7,3.3)
ROOMS[HOME]=Room('Central Rail Station',(26,60.98),(26,60.15),-math.pi/2,'#abb3b5','#395b78',STATION_FURN,('Rail attendant','Tickets to Ridgeview are available.'))
for key,(bounds,name,accent) in BUILDINGS.items():
 x1,y1,x2,y2=bounds;x=(x1+x2)/2; south=key in (LAB,DEPOT,'ridge_cafe','ridge_archive','east_cafe','east_market','east_hotel');face=y2 if south else y1;sign=1 if south else -1
 furn=LAB_FURN if key==LAB else (('desk',6,1.9,2.8,.8),('parcel',9.2,4.2,1.5,.9),('operations',2.2,3.3,2.1,.9),('shelf',2.2,7,2.2,.8)) if key==DEPOT else STATION_FURN if key==AWAY else (('desk',6,2.2,3,.8),('sofa',2.3,4.6,2,.8),('table',9.5,4.6,1.7,.9),('shelf',2.3,7,2,.8))
 staff=('Dr. Voss','I am recruiting a laboratory assistant.') if key==LAB else ('Research guard','Authorized research personnel only.') if key==DEPOT else ('Rail attendant','Return trains to Meridian City.') if key==AWAY else ('Manager','Welcome to Ridgeview.')
 ROOMS[key]=Room(name,(x,face+sign*.05),(x,face+sign*.85),sign*math.pi/2,'#a9b4b2',accent,furn,staff)
ROOMS[TRAIN]=Room('Intercity Express',(0,0),(0,0),0,'#8c9ca4','#355d79',(('railseat',2.2,2.4,2.5,.8),('railseat',9.8,2.4,2.5,.8),('railseat',2.2,4.5,2.5,.8),('railseat',9.8,4.5,2.5,.8),('railseat',2.2,7,2.5,.8),('railseat',9.8,7,2.5,.8)),('Conductor','Next stop is your destination.'))
from mansion import FLOORS, BOUNDS as ESTATE_BOUNDS, NAME as ESTATE_NAME
BUILDINGS[FLOORS[0]]=(ESTATE_BOUNDS,ESTATE_NAME,'#67534c')
ROADS+=(((108,11),(112.5,22.4)),)
TREES=((84,17.8),(94,22.5),(85,23.5),(91,12),(83,11),(96,9),(83,32),(95,25))
SOLIDS=[(x-.14,y-.14,x+.14,y+.14) for x,y in TREES]+[HOME_BOUNDS,(2,65.7,20,67.1),(81,33.1,99,34.5)]+[v[0] for v in BUILDINGS.values()]
def away(x,y):return AWAY_AREA[0]<=x<=AWAY_AREA[2] and AWAY_AREA[1]<=y<=AWAY_AREA[3]
def extra_walkable(x,y,r):
 return (r<=x<=32-r and 60-r<=y<=68-r) or (AWAY_AREA[0]+r<=x<=AWAY_AREA[2]-r and AWAY_AREA[1]+r<=y<=AWAY_AREA[3]-r)

@dataclass
class Spy:
 stage:int=0
 destination:str=''
 remaining:float=0.
 pursuit:Pursuit=field(default_factory=Pursuit)
 rewarded:bool=False
 @property
 def completed(self):return self.stage==9
 @property
 def instruction(self):
  return ('Meet the Chief for your assignment','Take the train to Ridgeview','Join Dr. Voss as an assistant','Calibrate the laboratory console','Collect the sealed parcel at Helix Research Lab','Escape the police in the marked car','Return the parcel to Dr. Voss','Inspect the revealed reactor','Return to HQ and report your discovery','Report accepted - free roam')[self.stage]
 @property
 def progress(self):return self.stage/9
 def snapshot(self):return dict(revision=2,stage=self.stage,destination=self.destination,remaining=self.remaining,rewarded=self.rewarded or self.completed,pursuit=self.pursuit.snapshot())
 def restore(self,data):
  if not isinstance(data,dict):return
  try:self.stage=max(0,min(9,int(data.get('stage',0))));self.remaining=max(0,min(8,float(data.get('remaining',0))))
  except (TypeError,ValueError):self.stage=0;self.remaining=0
  if data.get('revision')!=2 and self.stage in (5,6):self.stage={5:8,6:9}[self.stage]
  self.rewarded=self.completed or data.get('rewarded') is True
  if self.stage==5:self.pursuit.restore(data.get('pursuit',{}))
  self.destination=data.get('destination','') if data.get('destination') in (HOME,AWAY) else ''
 def advance(self,expected):
  if self.stage!=expected:return False
  self.stage+=1;return True
