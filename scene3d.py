"""A small CPU-rendered 3D engine: mesh faces, perspective camera and near clipping.
World coordinates are (x, y, height). All meshes are generated procedurally.
"""
import math
from game import BUILDINGS, APT_WALLS, TARGETS, W, H

SKY='#8db5cc'

def shade(c,k):
    return '#'+''.join(f'{min(255,max(0,int(int(c[i:i+2],16)*k))):02x}' for i in (1,3,5))

def face(out,pts,col):out.append((tuple(pts),col))

def box(out,x,y,z,w,d,h,col,angle=0):
    ca,sa=math.cos(angle),math.sin(angle)
    v=[(x+u*ca-v*sa,y+u*sa+v*ca,z+t) for t in (0,h) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
    for ids,k in (((0,1,5,4),.80),((1,2,6,5),.66),((2,3,7,6),.91),((3,0,4,7),.75),((4,5,6,7),1.12)):
        face(out,[v[i] for i in ids],shade(col,k))

def prism(out,x,y,z,rx,ry,h,col,n=8,angle=0,topscale=1):
    ca,sa=math.cos(angle),math.sin(angle)
    rings=[]
    for t,s in ((z,1),(z+h,topscale)):
        rings.append([(x+s*(rx*math.cos(a)*ca-ry*math.sin(a)*sa),y+s*(rx*math.cos(a)*sa+ry*math.sin(a)*ca),t) for a in [2*math.pi*i/n for i in range(n)]])
    for i in range(n):
        j=(i+1)%n;face(out,[rings[0][i],rings[0][j],rings[1][j],rings[1][i]],shade(col,.72+.23*math.cos(i*2*math.pi/n-.7)))
    face(out,rings[1],shade(col,1.12))

def flat(out,x1,y1,x2,y2,z,col):face(out,[(x1,y1,z),(x2,y1,z),(x2,y2,z),(x1,y2,z)],col)

def world():
    out=[]
    # Tiled ground avoids giant polygons obscuring nearer geometry in the painter.
    for x in range(-4,37,4):
        for y in range(-4,25,4):flat(out,x,y,x+4,y+4,-.04,'#799276' if (x+y)%8 else '#748e72')
    for x in range(0,W,2):
        flat(out,x,7,x+2,11.65,.005,'#aeb4af');flat(out,x,7.8,x+2,10.85,.015,'#464e58')
        flat(out,x+.15,9.26,x+1.05,9.34,.027,'#e1c68e')
        for y in (7.88,10.73):flat(out,x,y,x+2,y+.035,.027,'#ced0be')
    for x in (9.5,20):
        for y in range(0,H,2):
            if 7<=y+1<=11.65:continue
            flat(out,x-1.15,y,x+1.15,y+2,.004,'#aeb4af');flat(out,x-.77,y,x+.77,y+2,.014,'#464e58')
            flat(out,x-.035,y+.15,x+.035,y+1.15,.025,'#e1c68e')
        for i in range(7):flat(out,x-.7+i*.2,7.88,x-.6+i*.2,8.5,.03,'#e4e1d5')
    # Cutaway apartment: tile floor, low walls, furniture.
    for x in range(1,8):
        for y in range(1,7):flat(out,x,y,x+1,y+1,.03,'#c5a17b' if (x+y)%2 else '#cba883')
    flat(out,2.6,2.7,5.5,5.4,.04,'#71928d');flat(out,2.8,2.9,5.3,5.2,.045,'#91aca0')
    for x1,y1,x2,y2 in APT_WALLS:
        box(out,(x1+x2)/2,(y1+y2)/2,0,x2-x1,y2-y1,.85,'#d2c6b3')
    box(out,2.55,1.94,.05,2.0,.85,.28,'#745342');box(out,2.55,1.94,.33,1.95,.82,.18,'#e9e4d6');box(out,2.85,1.94,.51,1.3,.79,.07,'#648298');box(out,1.84,1.94,.51,.43,.62,.10,'#f6eee2')
    box(out,6.65,1.85,.02,1.45,.65,.85,'#835e45');box(out,6.65,1.85,.87,1.52,.72,.08,'#b89068');box(out,6.65,1.85,.95,.58,.12,.38,'#354550')
    box(out,6.6,4.65,.02,1.45,.82,.42,'#487c78');box(out,6.6,4.33,.44,1.45,.2,.34,'#487c78')
    flat(out,4.0,6.76,5.0,7.18,.05,'#c1a363')
    # Building shells + windows. Groups allow camera occluders to be cut away.
    buildings=[]
    for i,(x1,y1,x2,y2) in enumerate(BUILDINGS+[(28,18,31.5,19.6)]):
        group=[];h=[3.3,5.0,2.6,4.3,3.5,2.1][i];col=['#c9b79e','#94aab3','#cfab91','#9da9b6','#b8b7b0','#6b9a8f'][i]
        cx,cy=(x1+x2)/2,(y1+y2)/2
        box(group,cx,cy,0,x2-x1,y2-y1,h,col)
        box(group,cx,cy,h,x2-x1+.18,y2-y1+.18,.13,'#536773')
        box(group,cx,cy,h+.13,1.2,.85,.33,'#a1adb1')
        for floor in range(int(h//1.0)):
            z=.48+floor*1.0
            for j in range(max(1,int(x2-x1))):
                x=x1+.55+j*.9
                if x>x2-.25:continue
                for y in (y1-.012,y2+.012):
                    box(group,x,y,z,.52,.025,.53,'#35566b');box(group,x,y,z+.52,.58,.035,.05,'#bacbd1')
            for j in range(max(1,int(y2-y1))):
                y=y1+.55+j*.9
                if y>y2-.25:continue
                for x in (x1-.012,x2+.012):box(group,x,y,z,.025,.49,.53,'#35566b')
        for y in (y1-.025,y2+.025):box(group,cx,y,.03,.74,.06,1.3,'#314d56')
        buildings.append(((x1,y1,x2,y2),group))
    # Decorative street furniture, parked cars and trees.
    for x,y in [(1,9),(2,17),(4,18),(6,17),(11.5,6),(18,6),(22,6),(28,6),(31,2),(31,5),(1,17),(14,18),(17,18),(23,18),(26,18),(31.2,12)]:
        prism(out,x,y,0,.09,.09,1.0,'#795d43',6);prism(out,x,y,.75,.47,.47,.7,'#3f7954',7,topscale=.83);prism(out,x,y,1.4,.4,.4,.52,'#589365',7,topscale=.15)
    for x in (3,7,13,17,23,28):
        box(out,x,11.4,0,.08,.08,2.2,'#50616a');box(out,x,11.2,2.16,.14,.48,.09,'#50616a');box(out,x,10.99,2.12,.22,.24,.1,'#f8e3a1')
    for x,y,col in [(13,6.35,'#bf6247'),(15,6.35,'#a7bcc8'),(24,11.45,'#4e8aa8'),(5,11.45,'#d7aa4c')]:
        box(out,x,y,.13,1.45,.69,.31,col);box(out,x-.12,y,.44,.72,.57,.27,'#304a5b');box(out,x-.12,y,.71,.65,.54,.055,col)
        for dx in (-.47,.47):
            for dy in (-.34,.34):box(out,x+dx,y+dy,.05,.27,.13,.25,'#222d36')
        for dy in (-.20,.20):box(out,x+.73,y+dy,.24,.035,.14,.10,'#ffe9b4');box(out,x-.73,y+dy,.24,.035,.14,.10,'#b43734')
    return out,buildings


def character(out,x,y,angle,phase=0,player=False,police=False,color='#c08a68',skin='#b77f5f'):
    """Articulated low-poly character, local forward direction +v."""
    ca,sa=math.cos(angle-math.pi/2),math.sin(angle-math.pi/2)
    def p(u,v):return x+u*ca-v*sa,y+u*sa+v*ca
    def b(u,v,z,w,d,h,c):
        a,b=p(u,v);box(out,a,b,z,w,d,h,c,angle-math.pi/2)
    def r(u,v,z,rx,ry,h,c,n=8,scale=1):
        a,b=p(u,v);prism(out,a,b,z,rx,ry,h,c,n,angle-math.pi/2,scale)
    # Shadow + feet, split trousers and alternating stride.
    r(0,0,.009,.28,.24,.012,'#52665d',12,.98)
    jacket='#315b5b' if player else '#355d8e' if police else color
    pants='#35414e' if player else '#243c5b' if police else '#4d535d'
    swing=math.sin(phase)*.13
    for side in (-1,1):
        stride=side*swing
        b(side*.115,stride,.09,.15,.19,.42,pants)
        b(side*.115,stride+.06,.035,.19,.30,.12,'#e4dfd1' if player else '#232c38')
        b(side*.115,stride+.07,.03,.20,.31,.04,'#253139')
    b(0,0,.49,.40,.27,.19,pants)
    r(0,0,.64,.255,.17,.43,jacket,8,1.06)
    b(0,.16,.68,.085,.035,.37,'#d6c9a8' if player else '#30425a')
    if player:
        b(0,-.18,.77,.32,.13,.33,'#7f5b3d');b(0,-.25,.82,.25,.025,.13,'#a78052')
        for side in (-1,1):b(side*.13,-.19,.72,.055,.025,.39,'#c4a36b');b(side*.13,.17,.88,.055,.025,.19,'#b89a63')
        b(-.12,.17,.90,.08,.026,.08,'#dfba72')
    if police:
        b(-.12,.17,.92,.07,.026,.08,'#e8ce7a');b(0,0,.61,.42,.29,.07,'#202e42')
    for side in (-1,1):
        arm=-side*swing*.9
        b(side*.28,arm,.69,.14,.16,.36,jacket)
        b(side*.28,arm,.56,.13,.14,.16,skin)
    r(0,0,1.04,.09,.09,.10,skin,8)
    r(0,.015,1.12,.166,.14,.28,skin,8,.91)
    # Sculpted hair, ears, eyebrows and eyes on front surface.
    r(0,.005,1.31,.174,.15,.12,'#242c31',8,.83)
    for side in (-1,1):
        b(side*.159,.015,1.21,.038,.08,.09,skin)
        b(side*.067,.147,1.255,.045,.018,.025,'#242d34')
    b(0,.155,1.205,.047,.028,.042,shade(skin,1.07))
    if police:
        r(0,0,1.34,.19,.17,.08,'#23476d',8,.92);b(0,.15,1.33,.23,.15,.035,'#1f3451')


class Scene:
    def __init__(self):self.ground,self.buildings=world();self.angle=math.pi/2;self.last_camera=None
    @staticmethod
    def clip(poly,near=.15):
        out=[]
        for i,b in enumerate(poly):
            a=poly[i-1];ai=a[2]>=near;bi=b[2]>=near
            if ai!=bi:
                t=(near-a[2])/(b[2]-a[2]);out.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,near))
            if bi:out.append(b)
        return out
    def draw(self,c,g,paused=False):
        w=max(1,c.winfo_width());h=max(1,c.winfo_height());c.delete('all')
        c.create_rectangle(0,0,w,h,fill=SKY,outline='')
        for i in range(10):
            col=shade('#bdd0d8',.82+i*.018);c.create_rectangle(0,i*h/25,w,(i+1)*h/25,fill=col,outline='')
        fx,fy=math.cos(self.angle),math.sin(self.angle);rx,ry=fy,-fx
        # Camera follows the hero from above/behind, keeping a fixed view direction until Q/E.
        cx,cy,cz=g.x-fx*5.3,g.y-fy*5.3,3.6
        pitch=.32;cp,sp=math.cos(pitch),math.sin(pitch);focal=min(w*.80,h*1.13)
        def transform(p):
            x,y,z=p[0]-cx,p[1]-cy,p[2]-cz;along=x*fx+y*fy
            return x*rx+y*ry,z*cp+along*sp,along*cp-z*sp
        def project(p):
            a,b,d=transform(p)
            return (w*.5+a*focal/d,h*.47-b*focal/d) if d>.15 else None
        geometry=list(self.ground)
        for (x1,y1,x2,y2),faces in self.buildings:
            # Cut away buildings near the camera-to-player sightline so the hero stays visible.
            hit=any(x1-.15<cx+(g.x-cx)*t<x2+.15 and y1-.15<cy+(g.y-cy)*t<y2+.15 for t in [i/10 for i in range(11)])
            if hit:box(geometry,(x1+x2)/2,(y1+y2)/2,0,x2-x1,y2-y1,.55,'#a6b5b4')
            else:geometry.extend(faces)
        for a in g.agents:
            character(geometry,a.x,a.y,a.facing,g.elapsed*9 if a.path and a.wait<=0 else 0,police=a.kind=='police',color=a.color,skin='#b78263' if int(a.speed*100)%2 else '#d4a17d')
        character(geometry,g.x,g.y,g.facing,g.elapsed*12 if g.moving and not paused else 0,player=True)
        if not g.completed:
            tx,ty=TARGETS[g.stage];radius=.44+.07*math.sin(g.elapsed*5)
            for i in range(16):
                a=i*math.tau/16;b=(i+1)*math.tau/16
                face(geometry,[(tx+radius*math.cos(a),ty+radius*math.sin(a),.07),(tx+radius*math.cos(b),ty+radius*math.sin(b),.07),(tx+(radius+.07)*math.cos(b),ty+(radius+.07)*math.sin(b),.07),(tx+(radius+.07)*math.cos(a),ty+(radius+.07)*math.sin(a),.07)][::-1],'#f8d36d')
            z=1.8+.13*math.sin(g.elapsed*4)
            prism(geometry,tx,ty,z,.17,.17,.23,'#ffcf58',4,topscale=.12)
            prism(geometry,tx,ty,z-.20,.025,.025,.20,'#ffe499',4,topscale=6.8)
        polys=[]; floor=[]
        for points,col in geometry:
            # Cull back faces in world space (all mesh faces have outward winding).
            p0,p1,p2=points[:3];u=[p1[i]-p0[i] for i in range(3)];v=[p2[i]-p0[i] for i in range(3)]
            normal=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            if sum(n*d for n,d in zip(normal,(cx-p0[0],cy-p0[1],cz-p0[2])))<=0:continue
            pts=self.clip([transform(p) for p in points]);
            if len(pts)<3:continue
            coords=[(w*.5+a*focal/d,h*.47-b*focal/d) for a,b,d in pts]
            if max(x for x,y in coords)<0 or min(x for x,y in coords)>w or max(y for x,y in coords)<0 or min(y for x,y in coords)>h:continue
            depth=sum(p[2] for p in pts)/len(pts)
            if all(abs(p[2]-points[0][2])<1e-6 for p in points) and points[0][2]<=.071:
                floor.append((points[0][2],coords,col))
            else:polys.append((depth,coords,col))
        for _,pts,col in sorted(floor,key=lambda p:p[0])+sorted(polys,key=lambda p:-p[0]):c.create_polygon(*[v for p in pts for v in p],fill=col,outline='')
        if not g.completed:
            tx,ty=TARGETS[g.stage];p=project((tx,ty,2.25))
            dist=math.hypot(tx-g.x,ty-g.y)
            if p and 35<p[0]<w-35 and 15<p[1]<h-10:
                c.create_text(*p,text=f'{"EXIT" if g.stage==0 else "SAFEHOUSE" if g.stage==4 else "MARKER "+str(g.stage)}  {dist:.1f} m',font=('Segoe UI',10,'bold'),fill='#fff1bc')
            # Compass points to target even when it is offscreen.
            a=math.atan2(ty-g.y,tx-g.x)-self.angle;ax=w/2;ay=35;dx=-math.sin(a);dy=-math.cos(a)
            c.create_oval(ax-17,ay-17,ax+17,ay+17,fill='#1a3446',outline='#e8d299',width=1)
            c.create_polygon(ax+dx*12,ay+dy*12,ax-dx*6-dy*6,ay-dy*6+dx*6,ax-dx*6+dy*6,ay-dy*6-dx*6,fill='#ffdb77')
            c.create_text(ax,62,text=f'{dist:.1f} m TO OBJECTIVE',fill='#fff4d3',font=('Segoe UI',9,'bold'))
        # Small navigation map (not the game view).
        scale=min(4.0,w/180);mw,mh=W*scale,H*scale;ox=w-mw-15;oy=15
        c.create_rectangle(ox-6,oy-6,ox+mw+6,oy+mh+6,fill='#182a38',outline='#9bb6bd')
        for x1,y1,x2,y2 in BUILDINGS+APT_WALLS:c.create_rectangle(ox+x1*scale,oy+y1*scale,ox+x2*scale,oy+y2*scale,fill='#7c9299',outline='')
        if not g.completed:
            tx,ty=TARGETS[g.stage];c.create_oval(ox+tx*scale-3,oy+ty*scale-3,ox+tx*scale+3,oy+ty*scale+3,fill='#ffcf58',outline='')
        c.create_oval(ox+g.x*scale-3,oy+g.y*scale-3,ox+g.x*scale+3,oy+g.y*scale+3,fill='#69f0bd',outline='')
        c.create_text(16,h-15,text='THIRD PERSON  /  Q E ROTATE CAMERA',anchor='w',fill='#e9f3f2',font=('Segoe UI',9,'bold'))
        if paused or g.completed:
            c.create_rectangle(w*.13,h*.32,w*.87,h*.67,fill='#132433',outline='#79e5bc',width=2)
            c.create_text(w/2,h*.41,text='MISSION PASSED' if g.completed else 'PAUSED',fill='#79e5bc',font=('Segoe UI',26,'bold'))
            c.create_text(w/2,h*.51,text='125 CREDITS  +  110 XP' if g.completed else 'Press Esc or Resume',fill='white',font=('Segoe UI',16,'bold'))
            c.create_text(w/2,h*.60,text='Level 002 unlocked • not yet available' if g.completed else 'Progress saved locally',fill='#a9c0cd',font=('Segoe UI',11))


def character_preview(c):
    """Orthographic front / back render of the same mesh used in gameplay."""
    c.delete('all');c.create_rectangle(0,0,450,280,fill='#101e2c',outline='')
    for x in (120,330):
        c.create_oval(x-66,207,x+66,242,fill='#203b48',outline='#42636e')
    for x,angle,label in ((120,-math.pi/2,'FRONT'),(330,math.pi/2,'BACK')):
        faces=[];character(faces,0,0,angle,player=True)
        # View from negative world y, slightly above the model.
        view=(0,-.98,.20);polys=[]
        for pts,col in faces:
            a,b,d=pts[:3];u=[b[i]-a[i] for i in range(3)];v=[d[i]-a[i] for i in range(3)]
            n=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            if sum(k*j for k,j in zip(n,view))<=0:continue
            depth=sum(-p[1]*.98+p[2]*.20 for p in pts)/len(pts)
            coords=[(x+p[0]*130,220-(p[2]*.98+p[1]*.20)*130) for p in pts]
            polys.append((depth,coords,col))
        for _,pts,col in sorted(polys,key=lambda a:a[0]):c.create_polygon(*[v for p in pts for v in p],fill=col,outline='')
        c.create_text(x,258,text=label,fill='#b4c9d5',font=('Segoe UI',10,'bold'))
    c.create_text(225,15,text='PLAYER CHARACTER  /  FIELD EXPLORER',fill='#78e7bb',font=('Segoe UI',11,'bold'))
