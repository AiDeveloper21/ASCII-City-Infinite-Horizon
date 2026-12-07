"""Procedural room scenes, designed around the shared collision footprints."""
import math
import interiors as indoor

def build_room(parent,key):
    from graphics import box,sphere,cylinder,group,sign3d,make_car
    room=indoor.ROOMS[key];r=group(parent);w,d=room.width,room.depth;mid=w/2;wide=w>indoor.WIDTH;tile=2 if wide else 1
    box(r,(w/2,d/2,-.08),(w,d,.16),room.floor)
    for ix in range(0,int(w),tile):
        for iy in range(0,int(d),tile):
            box(r,(ix+tile/2,iy+tile/2,.001),(tile-.02,tile-.02,.012),room.floor if (ix+iy)%3 else '#c1b7a2')
    if wide:
        # Clear central aisle with contrasting floor runner and inset guide strips.
        box(r,(mid,d/2,.014),(3.1,d-2,.016),room.accent)
        for xx in (mid-1.48,mid+1.48):box(r,(xx,d/2,.025),(.035,d-2,.009),'#a29a83')
    # Cutaway walls keep the third-person camera unobstructed.
    for x,y,a,b in ((mid,.09,w,.18),(.09,d/2,.18,d),(w-.09,d/2,.18,d),((mid-1)/2,d-.09,mid-1,.18),(mid+1+(mid-1)/2,d-.09,mid-1,.18)):
        box(r,(x,y,.40),(a,b,.8),'#e4dfd3');box(r,(x,y,.82),(a+.04,b+.04,.065),room.accent)
        box(r,(x,y,.11),(a+.025,b+.025,.10),'#716e65')
    # Upper walls are cut away only on the camera-facing side.
    high=[]
    for side,x,y,a,b in (('back',mid,.09,w,.18),('left',.09,d/2,.18,d),('right',w-.09,d/2,.18,d)):
        wall=group(r);high.append((side,wall))
        box(wall,(x,y,1.72),(a,b,1.74),'#ded9ce')
        box(wall,(x,y,2.59),(a+.045,b+.045,.10),room.accent)
        if side=='back':
            for xx in (2,w-2):
                box(wall,(xx,.205,1.75),(2.6,.035,1.16),'#354e5b')
                box(wall,(xx,.23,1.75),(2.43,.035,1.00),'#7396ab',.6)
                for dx in (-.60,0,.60):box(wall,(xx+dx,.26,1.75),(.035,.04,1.02),'#d7e0dc')
            box(wall,(mid,.21,2.05),(3.9,.08,.46),room.accent)
            sign3d(wall,room.name.upper(),(mid,.28,1.92),.18,'#f6f2e5',180)
        else:
            for yy in (d*.25,d*.75):
                xx=.20 if side=='left' else w-.20
                box(wall,(xx,yy,1.77),(.035,1.95,1.0),'#6e8c98',.5)
                box(wall,(xx+(.035 if side=='left' else -.035),yy,1.77),(.035,.045,1.0),'#d2d7d2')
    from mansion import FLOORS
    if key in FLOORS[:2]:
        from mansion_graphics import stairs
        stairs(r,room)
    # Back wall accent, windows, lamps and door frame.
    for x in (2,w-2):
        box(r,(x,.13,.48),(2.1,.09,.52),'#4b6d83',.5)
        box(r,(x,.19,.48),(.055,.05,.52),'#d5dce0')
    if key!='intercity_train':box(r,(*room.exit,.024),(1.65,1.1,.028),'#32785d')
    portal=group(r)
    for x in (mid-.88,mid+.88):box(portal,(x,d-.17,1.04),(.18,.25,2.08),'#317e65')
    box(portal,(mid,d-.17,2.10),(2.0,.27,.31),'#205a49');sign3d(portal,'DOWN' if key in FLOORS[1:] else 'EXIT',(mid,d-.35,2.01),.23,'#effff1',0)
    sign3d(r,room.name.upper(),(mid,.22,.50),.18,'#f5f0e5',180)
    for x in (1,w-1):
        cylinder(r,(x,.75,.45),.07,.9,'#606963',24);sphere(r,(x,.75,.95),(.22,.22,.14),'#ffebc5',24)
    from district_graphics import custom_furniture
    for kind,x,y,a,b in room.furniture:
        if kind=='stairsolid':continue
        if custom_furniture(r,kind,x,y,a,b,room.accent):continue
        if kind=='parcel':
            box(r,(x,y,.37),(a,b,.74),'#52646d');box(r,(x,y,.755),(a+.05,b+.05,.03),'#a6bac1')
        elif kind=='containment':
            from ghost_graphics import cylinders
            cylinders(r,x,y,a,b)
        elif kind=='displaycar':
            box(r,(x,y,.04),(a,b,.07),'#6d767c');car=make_car(r,x,y,'#286b9c' if x<6 else '#ae394b',0);car.SetScale(1.30,1.30,1.30);car.SetPosition(x,y,.075)
        elif kind in ('counter','reception','checkout','desk','kitchen','coffee'):
            ht=.93 if kind!='desk' else .72
            box(r,(x,y,ht/2),(a*.97,b*.94,ht),room.accent if kind!='coffee' else '#4b4440')
            box(r,(x,y,ht+.045),(a,b,.09),'#d7c8b4')
            for j in range(1,int(a*2)):
                xx=x-a/2+j*.45
                if xx<x+a/2-.12:box(r,(xx,y+b*.48,ht*.47),(.018,.018,ht*.82),'#c1b6a6')
            if kind in ('reception','checkout','desk','counter'):
                for xx in (x-a*.24,x+a*.24):
                    box(r,(xx,y,ht+.10),(.35,.26,.06),'#313b42');box(r,(xx,y,ht+.29),(.43,.09,.32),'#252d34');box(r,(xx,y-.052,ht+.29),(.37,.016,.26),'#6f9aa8')
            if kind in ('coffee','kitchen'):
                box(r,(x,y,ht+.25),(.65,b*.85,.45),'#77878a',.5)
                for xx in (x-a*.28,x+a*.28):cylinder(r,(xx,y,ht+.13),.08,.17,'#e8dfce',24)
        elif kind in ('sofa','booth'):
            box(r,(x,y,.24),(a,b,.45),room.accent);box(r,(x,y-b*.34,.60),(a,b*.30,.36),room.accent)
            for xx in (x-a*.43,x+a*.43):box(r,(xx,y,.48),(a*.13,b,.29),room.accent)
            for j in (-1,1):box(r,(x+j*a*.20,y+b*.09,.48),(a*.36,b*.62,.10),'#7e9b94' if kind=='sofa' else '#b9a17e')
        elif kind in ('table','lowtable'):
            ht=.75 if kind=='table' else .42
            box(r,(x,y,ht),(a*.96,b*.90,.09),'#8d674c',.15)
            for xx in (-a*.37,a*.37):
                for yy in (-b*.32,b*.32):box(r,(x+xx,y+yy,ht/2),(.075,.075,ht),'#525e60')
            cylinder(r,(x,y,ht+.09),.10,.11,'#e7d8b2',24);sphere(r,(x,y,ht+.19),(.10,.10,.12),'#6b9674',16)
        elif kind=='bed':
            box(r,(x,y,.22),(a,b,.4),'#87694d');box(r,(x,y,.49),(a*.96,b*.96,.15),'#eae5df');box(r,(x,y+b*.13,.585),(a*.94,b*.65,.06),room.accent);box(r,(x,y-b*.32,.60),(a*.63,b*.24,.12),'#f5efe4')
        else:
            ht=1.6 if kind in ('wardrobe','locker') else 1.35
            box(r,(x,y,ht/2),(a,b,ht),'#8e887b' if kind=='shelf' else room.accent)
            if kind in ('shelf','produce'):
                for z in (.27,.68,1.09):
                    box(r,(x,y+b*.25,z),(a*.96,b*.45,.055),'#d7c8b4')
                    for j in range(5):
                        xx=x-a*.39+j*a*.195
                        if kind=='produce':sphere(r,(xx,y+b*.3,z+.11),(.10,.10,.10),['#b74d3d','#e3b450','#7b9b53'][j%3],16)
                        else:box(r,(xx,y+b*.3,z+.14),(a*.135,b*.24,.22),['#c78f62','#6a92a7','#d1bf85'][j%3])
            else:
                for xx in (x-a*.23,x+a*.23):box(r,(xx,y+b*.51,.85),(.055,.035,.25),'#d2c4ac')
    if key=='safehouse':
        # The safehouse doubles as a local courier dispatch counter.
        sign3d(r,'COURIER DISPATCH',(6,.30,2.45),.13,'#f2cf86',180)
        for xx,zz in ((5.45,1.16),(6.,1.13),(6.55,1.16)):
            box(r,(xx,2.3,zz),(.37,.38,.32),'#b68b56')
            box(r,(xx,2.3,zz+.165),(.055,.38,.013),'#e0c398')
            box(r,(xx+.06,2.3,zz+.169),(.13,.14,.009),'#ede8da')
    return r,portal,high
