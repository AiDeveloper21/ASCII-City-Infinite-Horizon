"""South district: shared solid footprints and accessible interior definitions."""
import math
from interiors import Room, ROOMS
# x1,y1,x2,y2, name, accent, height, room type
SPECS={
 'cinema':((2,23,9,28),'Eclipse Cinema','#78394c',4.6,'cinema'),
 'pharmacy':((13,23,18,28),'City Pharmacy','#388879',3.1,'shop'),
 'bookshop':((22,23,29,28),'Page & Co Books','#98634b',3.6,'shop'),
 'school':((2,33,9,38),'Horizon School','#3c668e',4.3,'school'),
 'hospital':((13,33,20,38),'Horizon Hospital','#39888e',5.0,'hospital'),
 'library':((24,33,30,38),'Nightfall Library','#655c83',4.2,'library'),
 'bakery':((2,18,6,20),'Morning Bakery','#bc8153',2.5,'shop'),
 'electronics':((22,18,26,20),'Nova Electronics','#456d90',2.7,'shop'),
}
# New buildings below old playable boundary, except small storefronts in existing open lots.
# Avoid old scenery and NPC spawn locations by keeping both small shops farther south.
SPECS['bakery']=((2,19.9,6,21.8),'Morning Bakery','#bc8153',2.5,'shop')
SPECS['electronics']=((24,19.9,29,21.8),'Nova Electronics','#456d90',2.7,'shop')
# South extension: six spacious accessible buildings, all face the central streets.
SPECS.update({
 'restaurant':((2,43,8,47),'Harbour Restaurant','#98634b',3.2,'restaurant'),
 'supermarket':((13,43,18.5,47),'Horizon Supermarket','#388879',3.6,'shop'),
 'fitness':((24,43,30,47),'Metro Fitness','#456d90',3.8,'fitness'),
 'music':((2,53,8,57),'Echo Music Shop','#655c83',3.1,'shop'),
 'museum':((13,53,18.5,57),'City Museum','#9a8062',4.5,'museum'),
 'community':((24,53,30,57),'Community Centre','#39888e',3.3,'community'),
 'agency':((13,18,18,21.1),'Meridian Research','#34495b',3.8,'agency'),
})
CITY_WIDTH,CITY_HEIGHT=32,60
# Shared asphalt geometry, road collision tests and minimap.
# The eastern connector links the original road at x=20 to the new spine.
ROADS=((20,15.5,2.0,10.0),(20,7.5,2.0,2.0),(9.5,7.5,2.0,2.0),(9.5,11.5,2.0,2.0),(20.65,19.8,3.0,2.6),(21.3,40,2.8,40),(10.9,40,2.9,40),
       (16,30.5,32,4.4),(16,40,32,4.0),(16,50,32,4.0),(16,59,32,2.0))
# Fronts on southern faces for the small shops, northern faces elsewhere.
SHOP=(('checkout',6,2.2,3.5,1),('shelf',2.0,4,1.8,.9),('shelf',10,4,1.8,.9),('shelf',2,6.6,1.8,.9),('shelf',10,6.6,1.8,.9))
FURNITURE={
 'shop':SHOP,
 'cinema':(('screen',6,1.0,7.4,.35),('seats',2.7,3.7,3.0,.75),('seats',9.3,3.7,3.0,.75),('seats',2.7,5.5,3.0,.75),('seats',9.3,5.5,3.0,.75),('seats',2.7,7.3,3.0,.75),('seats',9.3,7.3,3.0,.75)),
 'school':(('desk',6,2.0,3.1,.9),('desk',2.4,4.2,2.2,.75),('desk',9.6,4.2,2.2,.75),('desk',2.4,6.5,2.2,.75),('desk',9.6,6.5,2.2,.75),('board',6,.55,4,.25)),
 'hospital':(('reception',6,2.1,3.5,.9),('hospitalbed',2.2,4.2,2.1,1.15),('hospitalbed',9.8,4.2,2.1,1.15),('locker',1.2,7.3,1.0,1.5),('sofa',9.7,7.3,2.2,.85)),
 'library':(('desk',6,2,3,.9),('shelf',2.2,3.5,2.5,.75),('shelf',9.8,3.5,2.5,.75),('shelf',2.2,6.1,2.5,.75),('shelf',9.8,6.1,2.5,.75),('lowtable',6,5.4,1.3,.8)),
}
STAFF={'shop':('Shopkeeper','Welcome to the south district.'),'cinema':('Cinema manager','The screening room is open.'),'school':('Teacher','The school is closed for the evening.'),'hospital':('Doctor','Speak to me for medical treatment.'),'library':('Librarian','Please keep the reading room quiet.')}
FURNITURE.update({
 'restaurant':(('checkout',6,2.2,3.5,.9),('table',2.2,4.3,1.7,1.0),('table',9.8,4.3,1.7,1.0),('table',2.2,7.1,1.7,1.0),('table',9.8,7.1,1.7,1.0)),
 'fitness':(('reception',6,2.2,3.0,.8),('bench',2.5,4.5,1.8,.7),('bench',9.5,4.5,1.8,.7),('locker',1.4,7.0,.8,1.8),('locker',10.6,7.0,.8,1.8)),
 'museum':(('reception',6,2.0,3,.8),('lowtable',2.2,4.5,2.2,1.0),('lowtable',9.8,4.5,2.2,1.0),('lowtable',2.2,7,2.2,1.0),('lowtable',9.8,7,2.2,1.0)),
 'community':(('reception',6,2.2,3,.9),('sofa',2.4,4.4,2.3,.9),('sofa',9.6,4.4,2.3,.9),('desk',2.4,7,2.2,.8),('desk',9.6,7,2.2,.8)),
})
FURNITURE['agency']=(('desk',3,2.4,2.4,.85),('operations',9.5,1.5,2.8,.8),('sofa',2.2,5.0,2.2,.9),('locker',10.7,6.6,.8,2.0),('table',9.4,5.0,2.0,1.1))
STAFF['agency']=('Chief','Meridian Intelligence welcomes its newest agent.')
STAFF.update({'restaurant':('Host','Welcome to Harbour Restaurant.'),'fitness':('Trainer','The fitness centre is open.'),'museum':('Curator','Enjoy the exhibition.'),'community':('Coordinator','Welcome to the Community Centre.')})
for key,(bounds,name,accent,height,kind) in SPECS.items():
    x1,y1,x2,y2=bounds;x=(x1+x2)/2
    # Small shops face north, so their approaches are on the old district edge.
    face=y2 if y1 in (23,43) or key=='agency' else y1; sign=1 if y1 in (23,43) or key=='agency' else -1
    ROOMS[key]=Room('Meridian Intelligence HQ' if key=='agency' else name,(x,face+sign*.06),(x,face+sign*.85),sign*math.pi/2,'#a9a7a0',accent,FURNITURE[kind],STAFF[kind])
# Expanded Nightfall arenas use independent room dimensions; exterior doors are unchanged.
from dataclasses import replace
NIGHTFALL_LAYOUTS={
 'cinema':(24.,20.,(('screen',12,1.0,12,.35),)+tuple(
     ('seats',x,y,5.6,.85) for x in (5.,19.) for y in (4.5,8.,11.5,15.))),
 'school':(24.,22.,(('desk',12,2.6,3.0,.9),('board',12,.75,8,.25))+tuple(
     ('desk',x,y,2.4,.9) for x in (4.,8.,16.,20.) for y in (5.,9.,13.,17.))),
 'library':(26.,22.,(('desk',13,2.5,3.0,.9),)+tuple(
     ('shelf',x,y,4.,.9) for x in (5.,21.) for y in (5.,9.,13.,17.))+
     (('lowtable',9.5,3.2,1.6,.85),('lowtable',16.5,3.2,1.6,.85))),
}
for key,(width,depth,furniture) in NIGHTFALL_LAYOUTS.items():
    ROOMS[key]=replace(ROOMS[key],width=width,depth=depth,furniture=furniture)
BOUNDS=[s[0] for s in SPECS.values()]

TREES=((1.0,25.5),(31.0,25.5),(1.0,36.5),(31.0,36.5),(7.5,21.0),(19.0,21.0))
TREE_BOUNDS=[(x-.22,y-.22,x+.22,y+.22) for x,y in TREES]
