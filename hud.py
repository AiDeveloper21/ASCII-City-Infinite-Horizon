"""Resolution-aware, non-interactive screen-space HUD."""
from horror import HOSPITAL
from missions import journal, detail, MissionNotices
import math
from pursuit import GATES as CHASE_GATES
import vtk
from game import TARGETS, OBJECTIVES
import interiors as indoor

def rgb(h): return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))

class HUD:
    def __init__(self, window):
        self.window=window; self.r=vtk.vtkRenderer();self.r.SetLayer(2);self.r.InteractiveOff()
        window.SetNumberOfLayers(3);window.AddRenderer(self.r)
        self.r.SetPreserveColorBuffer(True);self.r.SetPreserveDepthBuffer(False)
        self.texts={};self.pause_props=[]
        def panel(x,y,w,h,c='#101c27',alpha=.91,pause=False):
            p=vtk.vtkPoints();p.SetNumberOfPoints(4)
            cells=vtk.vtkCellArray();cells.InsertNextCell(4)
            for i,(a,b) in enumerate(((x,y),(x+w,y),(x+w,y+h),(x,y+h))):p.SetPoint(i,a,b,0);cells.InsertCellPoint(i)
            poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(cells)
            co=vtk.vtkCoordinate();co.SetCoordinateSystemToNormalizedViewport()
            m=vtk.vtkPolyDataMapper2D();m.SetInputData(poly);m.SetTransformCoordinate(co)
            a=vtk.vtkActor2D();a.SetMapper(m);a.GetProperty().SetColor(*rgb(c));a.GetProperty().SetOpacity(alpha);self.r.AddViewProp(a)
            if pause:self.pause_props.append(a)
            return a,p
        self.panel=panel
        def text(key,content,x,y,size=15,c='#f1f5f5',bold=False,pause=False,center=False):
            a=vtk.vtkTextActor();a.SetInput(content);a.SetTextScaleModeToNone();a.GetPositionCoordinate().SetCoordinateSystemToNormalizedViewport();a.SetPosition(x,y)
            p=a.GetTextProperty();p.SetFontFamilyToArial();p.SetColor(*rgb(c));p.SetBold(bold);p.SetShadow(False);p.SetVerticalJustificationToCentered()
            if center:p.SetJustificationToCentered()
            self.r.AddViewProp(a);self.texts[key]=(a,size)
            if pause:self.pause_props.append(a)
            return a
        # Brief translucent damage flash and persistent critical-health vignette.
        self.hit_panels=[]
        for x,y,w,h in ((0,0,1,.045),(0,.955,1,.045),(0,.045,.035,.91),(.965,.045,.035,.91)):
            a,_=panel(x,y,w,h,'#c52035',0);self.hit_panels.append(a)
        self.hit_wash,_=panel(0,0,1,1,'#b20d22',0)
        self.weapon_panel=panel(.40,.876,.35,.098,'#101c27',.91)[0]
        self.weapon_title=text('weapon_title','',.414,.949,14,'#81d6c0',True)
        self.weapon_slots=text('weapon_slots','',.414,.916,11,'#e7c777')
        self.weapon_tip=text('weapon_tip','',.414,.889,10,'#e1e5e6')
        self.guide_panel=panel(.40,.775,.35,.095,'#101c27',.91)[0]
        self.guide_title=text('guide_title','',.414,.852,11,'#7ee8e8',True)
        self.guide_one=text('guide_one','',.414,.825,10,'#d0e5df')
        self.guide_two=text('guide_two','',.414,.798,10,'#d0e5df')
        self.combat_props=[self.weapon_panel,self.weapon_title,self.weapon_slots,self.weapon_tip,self.guide_panel,self.guide_title,self.guide_one,self.guide_two]
        # Persistent, non-modal chase objective. Reuses the weapon HUD space
        # while driving so it never covers the road, GPS or speedometer.
        self.chase_notice_props=[panel(.40,.876,.35,.098,'#101c27',.96)[0],
                                 panel(.40,.876,.004,.098,'#f0ce81',1)[0],
                                 text('chase_notice_title','MISSION 007 / POLICE PURSUIT',.414,.951,11,'#f0ce81',True),
                                 text('chase_notice_line1','Escape from the police and',.414,.922,15,bold=True),
                                 text('chase_notice_line2','give the parcel to the scientist.',.414,.895,15,bold=True)]
        for a in self.chase_notice_props:a.SetVisibility(False)
        self.hospital_legend=text('hospital_legend','',.78,.717,11,'#ff5264',True)
        for a in self.hit_panels+[self.hit_wash]+self.combat_props:a.SetVisibility(False)
        # Panels are deliberately separated from the center of the playing field.
        panel(.022,.785,.36,.193);panel(.022,.974,.36,.004,'#65d8b6',1)
        text('brand','INFINITE HORIZON  /  EARTH',.035,.950,12,'#81d6c0',True)
        text('title','01  /  FIRST STEPS',.035,.909,23,bold=True)
        text('objective','',.035,.861,16,bold=True)
        text('distance','',.035,.825,12,'#e7c777')
        panel(.035,.800,.334,.006,'#304652',1)
        self.progress,self.progress_pts=panel(.035,.800,.001,.006,'#65d8b6',1)
        # Minimap frame (map itself occupies .78,.745,.976,.945).
        panel(.768,.957,.218,.021,'#101c27',1);panel(.768,.735,.218,.010,'#101c27',1)
        panel(.768,.745,.012,.212,'#101c27',1);panel(.976,.745,.010,.212,'#101c27',1)
        text('maptitle','DISTRICT MAP',.780,.968,11,'#81d6c0',True)
        self.clock_panel=panel(.768,.675,.218,.034,'#101c27',.94)[0]
        self.clock_text=text('local_clock','',.780,.692,11,'#dbe7eb',True)
        # Player information and footer.
        panel(.022,.077,.36,.103);panel(.022,.077,.004,.103,'#65d8b6',1)
        text('health','',.035,.153,15,bold=True);text('credits','',.172,.153,15,'#f0ce81',True);text('xp','',.278,.153,15,'#8cceef',True)
        panel(.035,.105,.118,.009,'#314652',1);self.hp,self.hp_pts=panel(.035,.105,.118,.009,'#65d8b6',1)
        text('wanted','POLICE  /  CLEAR',.172,.112,11,'#a9bec9')
        panel(.022,.018,.956,.045,'#101c27',.92)
        text('controls','WASD Move    Shift Sprint    Q/E Camera    F5 Save    Esc Menu    F9 Exit    F10 Logout    F12 Photo',.5,.040,12,'#d8e6e9',center=True)
        panel(.614,.077,.364,.057);text('status','',.628,.106,12,'#d0e5df')
        panel(.614,.139,.364,.094);text('coach','',.628,.205,12,'#e7c777',True);text('vehicle','',.628,.165,13,'#d0e5df')
        # Large camera-relative pointer, always visible over the scene.
        self.nav_bg=panel(.414,.570,.172,.192,'#101c27',.82)[0]
        self.nav_title=text('nav_title','',.5,.737,13,'#7ee8e8',True,center=True)
        self.nav_hint=text('nav_hint','',.5,.594,13,'#f1f5f5',True,center=True)
        pts=vtk.vtkPoints();pts.SetNumberOfPoints(7);cells=vtk.vtkCellArray();cells.InsertNextCell(7)
        for i in range(7):cells.InsertCellPoint(i);pts.SetPoint(i,0,0,0)
        poly=vtk.vtkPolyData();poly.SetPoints(pts);poly.SetPolys(cells)
        co=vtk.vtkCoordinate();co.SetCoordinateSystemToNormalizedViewport();mapper=vtk.vtkPolyDataMapper2D();mapper.SetInputData(poly);mapper.SetTransformCoordinate(co)
        arrow=vtk.vtkActor2D();arrow.SetMapper(mapper);self.r.AddViewProp(arrow)
        self.nav_arrow=arrow;self.nav_pts=pts;self.nav_props=[self.nav_bg,self.nav_title,self.nav_hint,arrow]
        # Pause overlay: opaque panel on a translucent dimming veil.
        panel(0,0,1,1,'#050b12',.65,True);panel(.315,.245,.37,.51,'#101c27',.98,True);panel(.315,.748,.37,.007,'#65d8b6',1,True)
        text('pause_tag','INFINITE HORIZON  /  LEVEL 001',.5,.71,12,'#81d6c0',True,True,True)
        text('pause_title','GAME PAUSED',.5,.657,30,bold=True,pause=True,center=True)
        text('pause_sub','Your adventure is on hold.',.5,.608,13,'#b7c8d1',pause=True,center=True)
        for y,key,desc in ((.538,'ESC','Resume game'),(.472,'F5','Save progress'),(.406,'F10','Save and log out'),(.340,'F9','Save and exit to desktop')):
            panel(.344,y-.025,.312,.052,'#263a47' if key!='F9' else '#583b3b',1,True)
            text('pause_'+key,key,.36,y,15,'#f0ce81' if key=='F9' else '#81d6c0',True,True)
            text('pause_desc_'+key,desc,.416,y,14,pause=True)
        text('pause_status','',.5,.280,11,'#d0e5df',pause=True,center=True)
        # Weapon GPS menu, above the normal HUD, keyboard and mouse accessible.
        from navigation import MENU_ROWS
        self.menu_props=[];self.menu_rows=[]
        def mp(*args):
            a=panel(*args)[0];self.menu_props.append(a);return a
        def mt(*args,**kw):
            a=text(*args,**kw);self.menu_props.append(a);return a
        mp(0,0,1,1,'#050b12',.72);mp(.27,.12,.46,.76,'#101c27',.99);mp(.27,.872,.46,.008,'#65e7e2',1)
        mt('gps_menu_tag','ARMOURY / EQUIP OR LOCATE',.29,.838,12,'#80e4d9',True)
        mt('gps_menu_heading','Choose your weapon',.29,.790,29,bold=True)
        mt('gps_menu_sub','Click or press 1-4 to equip or locate.',.29,.735,14,'#c1d1dc')
        for i,y in enumerate(MENU_ROWS):
            self.menu_rows.append(mp(.29,y-.048,.42,.096,'#263a47',1))
            mt('gps_num'+str(i),str(i+1),.306,y,21,'#80e4d9',True)
            mt('gps_name'+str(i),'',.35,y+.019,17,bold=True)
            mt('gps_loc'+str(i),'',.35,y-.021,13,'#bed3df')
            mt('gps_state'+str(i),'',.61,y,11,'#edc979',True)
        mp(.29,.15,.42,.055,'#30414d',1)
        mt('gps_cancel','0 Cancel GPS  /  Esc Close',.5,.177,14,'#e2edf0',True,center=True)
        # Mission status is separate from the transient save message.
        self.notice_tracker=None
        self.status_props=[];self.toast_props=[];self.journal_props=[]
        def np(items,*args):
            a=panel(*args)[0];items.append(a);return a
        def nt(items,*args,**kw):
            a=text(*args,**kw);items.append(a);return a
        np(self.status_props,.022,.192,.36,.095,'#101c27',.94)
        self.mission_state=nt(self.status_props,'mission_state','',.035,.260,12,'#e7c777',True)
        nt(self.status_props,'mission_count','',.035,.231,12,'#e5edef')
        nt(self.status_props,'journal_shortcut','N  Mission journal',.035,.207,10,'#81d6c0')
        np(self.toast_props,.30,.31,.40,.115,'#101c27',.97)
        self.toast_accent=np(self.toast_props,.30,.417,.40,.008,'#65d8b6',1)
        self.toast_title=nt(self.toast_props,'toast_title','',.5,.386,21,'#65d8b6',True,center=True)
        nt(self.toast_props,'toast_body','',.5,.343,13,'#f1f5f5',center=True)
        np(self.journal_props,0,0,1,1,'#050b12',.76)
        np(self.journal_props,.20,.10,.60,.80,'#101c27',.99)
        np(self.journal_props,.20,.892,.60,.008,'#65d8b6',1)
        nt(self.journal_props,'journal_heading','MISSION JOURNAL',.225,.85,27,'#f1f5f5',True)
        nt(self.journal_props,'journal_summary','',.225,.795,14,'#81d6c0',True)
        self.row_state=[]
        for i,y in enumerate((.750,.690,.630,.570,.510,.450,.390,.330,.270)):
            np(self.journal_props,.225,y-.027,.55,.056,'#263a47',1)
            nt(self.journal_props,'mission_name'+str(i),'',.240,y+.012,13,bold=True)
            self.row_state.append(nt(self.journal_props,'mission_flag'+str(i),'',.625,y+.012,11,'#e7c777',True))
            nt(self.journal_props,'mission_next'+str(i),'',.240,y-.014,10,'#c5d8df')
        nt(self.journal_props,'journal_detail','',.225,.220,12,'#e7c777',True)
        nt(self.journal_props,'journal_hint','',.225,.186,12,'#d0e5df')
        nt(self.journal_props,'journal_footer','N / Esc Close     F5 Save     F9 Save and exit',.5,.134,13,'#81d6c0',True,center=True)
        for a in self.toast_props+self.journal_props:a.SetVisibility(False)
        self.set_paused(False)
        for a in self.menu_props:a.SetVisibility(False)
    def set_paused(self,value):
        for a in self.pause_props:a.SetVisibility(value)
    def update(self,g,angle,status,paused,gps=None,weapon_menu=False,journal_open=False,daylight=None):
        def set_(k,s):
            a=self.texts[k][0];s=str(s).replace('|','/').replace('$','USD ')
            if a.GetInput()!=s:a.SetInput(s)
        v=g.driving
        active=g.horror_active;flash=g.horror.damage_flash if active else 0.
        edge=max(.38 if active and g.health<=35 else 0.,min(.85,flash*1.8))
        for a in self.hit_panels:a.SetVisibility(bool(edge and not paused));a.GetProperty().SetOpacity(edge)
        self.hit_wash.SetVisibility(bool(flash and not paused));self.hit_wash.GetProperty().SetOpacity(min(.19,flash*.40))
        chase_notice=bool(g.chase_driving and not (paused or weapon_menu or journal_open))
        for a in self.combat_props:a.SetVisibility(active and not paused and not chase_notice)
        for a in self.chase_notice_props:a.SetVisibility(chase_notice)
        if chase_notice:
            cleared=g.spy.pursuit.cleared
            set_('chase_notice_title','MISSION 007 / PURSUIT CLEARED' if cleared else 'MISSION 007 / POLICE PURSUIT')
            set_('chase_notice_line1','Police pursuit cleared.' if cleared else 'Escape from the police and')
            set_('chase_notice_line2','Give the parcel to the scientist.' if cleared else 'give the parcel to the scientist.')
        self.hospital_legend.SetVisibility(not paused and not v.campus)
        self.hospital_legend.GetTextProperty().SetColor(*rgb('#ff5264'))
        set_('hospital_legend',('+ HOSPITAL / J' if active else '+ HOSPITAL') if not g.room else 'J / HOSPITAL ROUTE' if active else '')
        if active:
            from combat import WEAPONS,LOCATIONS
            arsenal=g.horror.arsenal
            set_('weapon_title',f'{arsenal.selected+1} / {arsenal.weapon.name.upper()}')
            set_('weapon_slots','   '.join(f'{i+1} '+('READY' if i in arsenal.owned else 'LOCKED') for i in range(4)))
            tip='K Choose weapon / 1-4 Equip / T Fire'
            if g.weapon_pickup:
                dist=math.dist((g.x,g.y),g.weapon_pickup);name=WEAPONS[LOCATIONS[g.room]].name
                tip='F - Collect '+name if dist<=1.2 else f'{name} crate / {dist:.1f} m'
            elif not g.room and len(arsenal.owned)<4:
                tip='Supplies: Centre / Pharmacy / Electronics'
            set_('weapon_tip',tip)
            set_('guide_title','WEAPON CHOICE / K OPEN MENU')
            set_('guide_one','2 Photon: Centre   3 Arc: Pharmacy')
            set_('guide_two','4 Nova: Electronics   F Collect')
            if g.weapon_destination:
                key=g.weapon_destination;set_('guide_one','TRACKING: '+WEAPONS[LOCATIONS[key]].name)
                set_('guide_two',indoor.ROOMS[key].name+(' / route queued' if g.needs_hospital or g.horror.enemies else ' / follow cyan route'))
        if g.completed:
            set_('title','02  /  LICENSE TO DRIVE');set_('pause_tag','INFINITE HORIZON  /  LEVEL 002')
            set_('objective',v.instruction)
            if g.target is not None:
                tx,ty=g.target;b=(math.atan2(ty-g.y,tx-g.x)-angle+math.pi)%(2*math.pi)-math.pi
                direction='FORWARD' if abs(b)<math.pi/4 else 'BEHIND' if abs(b)>3*math.pi/4 else 'LEFT' if b>0 else 'RIGHT'
                distance=math.dist((g.x,g.y),g.target)
                set_('distance',('EXIT' if v.stage==4 else f'{v.gate}/5 GATES')+f'  /  {distance:.1f} m  /  {direction}')
                if v.stage==4 and v.campus and distance<1.4:set_('objective','Press F to return to the city')
            else:set_('distance','PASSED  /  +125 CR  +110 XP' if v.stage==4 else '')
            set_('coach',v.advice);set_('vehicle',f'SPEED {abs(v.speed)*3.6:04.1f} km/h   /   DAMAGE {v.damage}%' if v.in_car else 'DRIVING ACADEMY  /  INSTRUCTOR')
            set_('controls','W/S Throttle/Reverse   A/D Steer   Space Brake   R Retry   F Interact   H Horn   M Sound   Esc Menu   F9 Exit' if v.in_car else 'WASD Move   Q/E Camera   F Interact   M Sound   F5 Save   Esc Menu   F9 Exit   F10 Logout')
        else:
            set_('title','01  /  FIRST STEPS');set_('pause_tag','INFINITE HORIZON  /  LEVEL 001')
            set_('controls','WASD Move   Shift Sprint   Q/E Camera   M Sound   F5 Save   Esc Menu   F9 Exit   F10 Logout')
            set_('coach','CITY PATROL  /  ALL CLEAR');set_('vehicle','Follow the golden checkpoint')
            x,y=TARGETS[g.stage];b=(math.atan2(y-g.y,x-g.x)-angle+math.pi)%(2*math.pi)-math.pi
            direction='FORWARD' if abs(b)<math.pi/4 else 'BEHIND' if abs(b)>3*math.pi/4 else 'LEFT' if b>0 else 'RIGHT'
            set_('objective',OBJECTIVES[g.stage]);set_('distance',f'{g.stage}/5 CHECKPOINTS   /   {math.hypot(x-g.x,y-g.y):.1f} m   /   {direction}')
        if g.room:
            set_('title',indoor.ROOMS[g.room].name.upper());set_('brand','INFINITE HORIZON  /  INTERIOR');set_('maptitle','INTERIOR MAP')
            set_('objective',g.interaction_hint);set_('distance',f'EXIT  /  {math.dist((g.x,g.y),g.room_exit):.1f} m')
            set_('coach','INDOOR EXPLORATION');set_('vehicle','Approach a person to speak')
            set_('controls','WASD Move   Q/E Camera   F Talk/Exit   M Sound   F5 Save   Esc Menu   F9 Exit')
        else:
            set_('brand','INFINITE HORIZON  /  EARTH');set_('maptitle','DISTRICT MAP')
            if g.interaction_hint:set_('coach',g.interaction_hint)
            if not g.completed:set_('controls','WASD Move   Shift Sprint   Q/E Camera   F Interact   M Sound   Esc Menu   F9 Exit')
        progress=(v.stage+v.gate/5 if v.stage==2 else v.stage)/4 if g.completed else g.stage/5
        if g.courier_active:
            c=g.courier
            set_('title','03  /  CORNER COURIER');set_('pause_tag','INFINITE HORIZON  /  LEVEL 003')
            set_('objective',c.instruction)
            set_('coach',g.interaction_hint or ('DISPATCH / SAFEHOUSE' if c.destination=='safehouse' else 'SCHEDULER / NEXT DELIVERY'))
            set_('vehicle',f'PARCELS {c.inventory}/3   /   DELIVERED {c.delivered}/3')
            set_('controls','WASD Move   Q/E Camera   F Interact   M Sound   F5 Save   Esc Menu   F9 Exit   F10 Logout')
            if g.target is not None:
                tx,ty=g.target;b=(math.atan2(ty-g.y,tx-g.x)-angle+math.pi)%(2*math.pi)-math.pi
                direction='FORWARD' if abs(b)<math.pi/4 else 'BEHIND' if abs(b)>3*math.pi/4 else 'LEFT' if b>0 else 'RIGHT'
                set_('distance',f'{math.dist((g.x,g.y),g.target):.1f} m  /  {direction}'+('  /  EXIT' if g.room and g.target==g.room_exit else ''))
            else:set_('distance','PASSED / +125 CR +110 XP')
            if c.completed and g.room:set_('distance','PASSED / EXIT TO CITY')
            progress=c.progress
        if g.hunt_active:
            h=g.active_hunt;ghost=h.ghost
            set_('title','04  /  GHOST RESPONSE');set_('pause_tag','INFINITE HORIZON  /  LEVEL 004')
            set_('objective',h.instruction);progress=h.progress
            set_('controls','WASD Move   Q/E Camera   T Fire   G Capture   F Interact   M Sound   F9 Exit')
            set_('coach',g.interaction_hint or ('SPECTRAL RESPONSE / NEXT SITE' if h.joined else 'FOLLOW CENTRE MARKER'))
            set_('vehicle',f'CYLINDERS {h.captured}/3   /   '+(f'GHOST {ghost.hp}/{ghost.maximum}' if ghost else 'ECTO BLASTER READY' if h.joined else 'GEAR NOT ISSUED'))
            if ghost:set_('coach',('WEAKENED - G TO CAPTURE' if ghost.weak else f'{ghost.state} - HOLD T TO FIRE'))
            if g.target is not None:
                tx,ty=g.target;b=(math.atan2(ty-g.y,tx-g.x)-angle+math.pi)%(2*math.pi)-math.pi
                direction='FORWARD' if abs(b)<math.pi/4 else 'BEHIND' if abs(b)>3*math.pi/4 else 'LEFT' if b>0 else 'RIGHT'
                set_('distance',f'{math.dist((g.x,g.y),g.target):.1f} m  /  {direction}'+('  /  EXIT' if g.room and g.target==g.room_exit else ''))
            else:set_('distance','PASSED / LEVEL 005 UNLOCKED')
            if h.completed and g.room:set_('distance','PASSED / EXIT TO CITY')
        if g.horror_active:
            h=g.horror;ghost=h.ghost
            set_('title','05  /  NIGHTFALL');set_('pause_tag','INFINITE HORIZON  /  LEVEL 005')
            set_('objective','Visit hospital for treatment' if g.needs_hospital else 'Find '+WEAPONS[LOCATIONS[g.weapon_destination]].name if g.weapon_destination and not h.enemies else h.instruction)
            set_('coach',(g.interaction_hint or ('HOSPITAL ROUTE ACTIVE' if g.needs_hospital else 'FOLLOW LARGE CYAN ARROW' if g.weapon_destination else 'FOLLOW MISSION MARKER')) if not ghost else ('WEAKENED - G TO CAPTURE' if ghost.weak else ghost.state))
            set_('controls','WASD Move   Shift Sprint   1-4 Weapon   T Fire   G Capture   J Hospital   K Weapons   L Route line   F Interact   F9 Exit')
            set_('vehicle',f'GHOSTS LEFT {len(h.enemies)} / TARGET HP {ghost.hp}' if ghost else f'SITES CLEARED {h.captured}/3  /  '+('INJURED' if g.health<100 else 'HEALTHY'))
            if g.target is None:set_('distance','PASSED / LEVEL 006 UNLOCKED')
            else:
                tx,ty=g.target;b=(math.atan2(ty-g.y,tx-g.x)-angle+math.pi)%(2*math.pi)-math.pi
                direction='FORWARD' if abs(b)<math.pi/4 else 'BEHIND' if abs(b)>3*math.pi/4 else 'LEFT' if b>0 else 'RIGHT'
                set_('distance',f'{math.dist((g.x,g.y),g.target):.1f} m / {direction}'+(' / EXIT' if g.room and g.target==g.room_exit else ''))
                if g.room==HOSPITAL:set_('coach',g.interaction_hint)
            if gps and gps.kind:
                instruction=gps.instruction(g,angle);set_('distance',instruction)
                if gps.kind=='weapon':set_('guide_two',instruction if g.horror.weapon_path_visible else 'Arrow only / L show route line')
                if instruction.startswith('ARRIVED'):set_('coach',instruction)
        if g.agency_active:
            set_('title','06  /  SECRET APPOINTMENT');set_('pause_tag','INFINITE HORIZON  /  LEVEL 006');progress=g.agency.progress
            if not g.needs_hospital and not g.weapon_destination:
                set_('objective',g.agency.instruction)
                set_('coach',g.interaction_hint or ('AGENT CREDENTIALS ACTIVE' if g.agency.completed else 'CONFIDENTIAL / FOLLOW GOLD ARROW'))
                set_('vehicle','MERIDIAN INTELLIGENCE / AGENT' if g.agency.completed else 'APPOINTMENT / CHIEF EXPECTING YOU')
                set_('distance','PASSED / LEVEL 007 UNLOCKED' if g.agency.completed else gps.instruction(g,angle) if gps and gps.kind=='agency' else '')
            if g.room=='agency' and g.dialogue_until>g.elapsed and g.interaction_message:
                from textwrap import wrap
                lines=wrap(g.interaction_message,42);set_('coach',lines[0]);set_('vehicle',' '.join(lines[1:])[:48])
        if g.spy_active:
            set_('title','07  /  UNDERCOVER IN RIDGEVIEW');set_('pause_tag','INFINITE HORIZON  /  LEVEL 007');progress=g.spy.progress
            if not g.needs_hospital and not g.weapon_destination:
                set_('objective',g.spy.instruction);set_('coach',g.interaction_hint or 'CLASSIFIED / FOLLOW GOLD ARROW')
                set_('vehicle','INTERCITY EXPRESS' if g.room=='intercity_train' else 'RIDGEVIEW / UNDERCOVER' if g.in_ridgeview else 'MERIDIAN CITY / SECRET AGENT')
                set_('distance','PASSED / LEVEL 008 UNLOCKED' if g.spy.completed else gps.instruction(g,angle) if gps and gps.kind=='spy' else '')
            if g.dialogue_until>g.elapsed and g.interaction_message:
                from textwrap import wrap
                lines=wrap(g.interaction_message,42);set_('coach',lines[0]);set_('vehicle',' '.join(lines[1:])[:48])
            if getattr(g,'chase_active',False):
                c=g.spy.pursuit;set_('objective','POLICE PURSUIT - escape by car' if c.in_car else 'Take parcel to the marked mission car');set_('coach',g.interaction_hint or 'Follow the gold marker');set_('vehicle',f'SPEED {abs(c.speed)*3.6:.0f} km/h / DAMAGE {c.damage}%' if c.in_car else 'SEALED PARCEL ACQUIRED');set_('distance',f'CHASE {c.gate}/{len(CHASE_GATES)} / ALERT {min(100,int(c.pressure/2.5*100))}%' if c.in_car else 'F - Enter car when close')
        if g.mansion_active:
            m=g.mansion;set_('title','08  /  THE VOSS ESTATE');set_('pause_tag','INFINITE HORIZON  /  LEVEL 008');progress=m.progress
            if not g.needs_hospital and (not g.weapon_destination or m.guards):
                set_('objective',m.instruction);set_('coach',g.interaction_hint or 'FOLLOW GOLD MISSION ARROW');set_('vehicle',f'GUARDS LEFT {len(m.guards)} / FLOOR {m.stage-1}/3' if m.guards else 'PORTAL BREACH / LEVEL 009' if m.completed else 'MERIDIAN INTELLIGENCE / ESTATE')
                set_('distance',('TARGET HP '+str(min(m.guards,key=lambda e:math.dist(e.pos,(g.x,g.y))).hp)) if m.guards else gps.instruction(g,angle) if gps and gps.kind=='spy' else 'LEVEL 009 UNLOCKED' if m.completed else '')
            if g.room in __import__('mansion').FLOORS and not m.completed:
                set_('controls','WASD Move   Shift Sprint   T Punch   Y Kick   U Block   F Interact   F9 Exit')
                set_('hospital_legend','CHECKPOINT RESPAWN')
                self.hospital_legend.GetTextProperty().SetColor(*rgb('#81d6c0'))
                set_('weapon_title','HAND-TO-HAND COMBAT');set_('weapon_slots','T PUNCH    Y KICK    U BLOCK');set_('weapon_tip','Close range / Alternate attacks')
                set_('guide_title','MELEE TRAINING');set_('guide_one','Hold U to reduce damage');set_('guide_two','Red ring: incoming attack')
                if m.guards:set_('coach','BLOCKING' if m.blocking else 'T Punch / Y Kick / U Block')
                if m.respawn_notice>0:
                    set_('guide_title','CHECKPOINT RESPAWN');set_('guide_one','Health restored / 100 HP');set_('guide_two','Get ready...' if m.respawn_grace>0 else 'Defeated guards stay defeated')
                    set_('coach','RESPAWNED - '+('GET READY' if m.respawn_grace>0 else 'CONTINUE FIGHTING'))
            if g.dialogue_until>g.elapsed and g.interaction_message:
                from textwrap import wrap
                lines=wrap(g.interaction_message,42);set_('coach',lines[0]);set_('vehicle',' '.join(lines[1:])[:48])
        if g.invasion_active:
            inv=g.invasion;progress=inv.progress;set_('title','09  /  SUPERNATURAL INVASION');set_('pause_tag','INFINITE HORIZON  /  LEVEL 009')
            if not g.needs_hospital and not g.weapon_destination:
                set_('guide_title','PROTECTION DIAMOND / '+('ACTIVE' if inv.diamond else 'REQUIRED'))
                set_('guide_one','Creatures retreat within 5 m' if inv.diamond else 'Location: Ridgeview Archive')
                set_('guide_two','Permanent protection in both cities' if inv.diamond else 'Follow gold GPS / F to collect')
                set_('objective',inv.instruction);set_('coach',g.interaction_hint or 'FOLLOW GOLD ARROW / '+('FIND BOTH ALLIES' if inv.diamond else 'FIND DIAMOND FIRST'));set_('vehicle',f'ALLIES {len(inv.met)}/2 / DIAMOND '+('ACTIVE' if inv.diamond else 'MISSING'));set_('distance',gps.instruction(g,angle) if gps and gps.kind else 'FREE ROAM / LEVEL 010' if inv.completed else '')
                if inv.diamond:
                    set_('coach',g.interaction_hint or 'DIAMOND ACTIVE - CREATURES REPELLED')
                if not inv.diamond and g.street_creatures and min(math.dist(e.pos,(g.x,g.y)) for e in g.street_creatures)<3.5:
                    set_('coach','CREATURE NEARBY - T fire / Shift sprint');set_('distance','THREAT HP '+str(min(g.street_creatures,key=lambda e:math.dist(e.pos,(g.x,g.y))).hp))
            if g.dialogue_until>g.elapsed and g.interaction_message:
                from textwrap import wrap
                lines=wrap(g.interaction_message,42);set_('coach',lines[0]);set_('vehicle',' '.join(lines[1:])[:48])
        set_('wanted','POLICE / PURSUIT' if getattr(g,'chase_driving',False) and not g.spy.pursuit.cleared else 'POLICE / ALERT' if getattr(g,'chase_active',False) and not g.spy.pursuit.cleared else 'POLICE / CLEAR')
        if getattr(g,'chase_driving',False) and g.dialogue_until>g.elapsed and g.interaction_message:
            set_('coach',g.interaction_message[:47])
        self.hp.GetProperty().SetColor(*rgb('#ef7076' if g.health<=35 else '#e6bc69' if g.health<70 else '#65d8b6'))
        set_('health',f'HP {g.health}');set_('credits',f'CR {g.credits}');set_('xp',f'XP {g.xp}')
        # Keep status bounded to the panel and remove duplicated navigation text.
        status=status.split('  /  ',1)[1] if status.startswith('TARGET ') and '  /  ' in status else status
        if status.startswith('125 CR +'):status='Free roam available'
        if g.dialogue_until>g.elapsed and g.interaction_message and not g.courier_active and not getattr(g,"chase_driving",False):
            from textwrap import wrap
            lines=wrap(g.interaction_message,width=42)
            set_('coach',lines[0]);set_('vehicle',' '.join(lines[1:])[:46])
        if len(status)>45:status=status[:42]+'...'
        set_('status',status);set_('pause_status',status)
        for p,x,y,w,h in ((self.progress_pts,.035,.800,.334*min(1,progress),.006),(self.hp_pts,.035,.105,.118*max(0,min(1,g.health/100)),.009)):
            for i,(a,b) in enumerate(((x,y),(x+w,y),(x+w,y+h),(x,y+h))):p.SetPoint(i,a,b,0)
            p.Modified()
        # Bearing is relative to camera, positive angles are screen-left.
        close_combat=bool(g.room in __import__('mansion').FLOORS and g.mansion.guards and not g.needs_hospital and min(math.dist(e.pos,(g.x,g.y)) for e in g.mansion.guards)<3.5)
        close_combat=close_combat or bool(g.street_creatures and not g.invasion.diamond and not g.needs_hospital and min(math.dist(e.pos,(g.x,g.y)) for e in g.street_creatures)<3.5)
        visible=bool(g.target is not None and not paused and not weapon_menu and not close_combat)
        for a in self.nav_props:a.SetVisibility(visible)
        if visible:
            pos=(g.x,g.y);p=gps.next_point(pos) if gps and gps.kind else g.target
            kind=gps.kind if gps else None
            instruction=gps.instruction(g,angle) if kind else ''
            color='#ff5264' if kind=='hospital' else '#65e7e2' if kind=='weapon' else '#f0ce81'
            set_('nav_title','HOSPITAL GPS' if kind=='hospital' else 'WEAPON GPS' if kind=='weapon' else 'AGENCY GPS' if kind=='agency' else (('ALLY GPS' if g.invasion.diamond else 'DIAMOND GPS') if g.invasion_active else 'ESTATE MISSION GPS' if g.mansion_active else 'SPY MISSION GPS') if kind=='spy' else 'MISSION DIRECTION')
            self.nav_title.GetTextProperty().SetColor(*rgb(color));self.nav_arrow.GetProperty().SetColor(*rgb(color))
            if instruction.startswith('ARRIVED'):
                self.nav_arrow.SetVisibility(False);set_('nav_hint','PRESS F');set_('nav_title','DESTINATION REACHED')
            elif p is None:
                self.nav_arrow.SetVisibility(False);set_('nav_hint','MOVE TO OPEN SPACE')
            else:
                bearing=(math.atan2(p[1]-g.y,p[0]-g.x)-angle+math.pi)%(2*math.pi)-math.pi
                w,h=self.window.GetSize();ratio=h/max(1,w)
                for i,(x,y) in enumerate(((0,.059),(-.048,.004),(-.020,.004),(-.020,-.041),(.020,-.041),(.020,.004),(.048,.004))):
                    self.nav_pts.SetPoint(i,.5+(x*math.cos(bearing)-y*math.sin(bearing))*ratio,.665+x*math.sin(bearing)+y*math.cos(bearing),0)
                self.nav_pts.Modified()
                distance=gps.distance if kind else math.dist(pos,g.target)
                set_('nav_hint',f'{distance:.1f} m  /  '+('PATH' if kind else 'DIRECT'))
        self.set_paused(paused and not weapon_menu)
        for a in self.menu_props:a.SetVisibility(weapon_menu and active)
        if weapon_menu and active:
            for i,weapon in enumerate(WEAPONS):
                key=next((key for key,n in LOCATIONS.items() if n==i),None)
                owned=i in g.horror.arsenal.owned;tracking=key is not None and g.weapon_destination==key
                set_('gps_name'+str(i),weapon.name)
                set_('gps_loc'+str(i),('Already in your inventory' if owned else indoor.ROOMS[key].name)+f'  /  {weapon.damage} HP')
                set_('gps_state'+str(i),'EQUIPPED' if i==g.horror.arsenal.selected else 'EQUIP' if owned else 'TRACKING' if tracking else 'LOCATE >')
                self.menu_rows[i].GetProperty().SetColor(*rgb('#275657' if tracking else '#263a47'))
        if self.notice_tracker is None:self.notice_tracker=MissionNotices(g)
        notice=self.notice_tracker.poll(g)
        rows=journal(g);finished=sum(r.state=='COMPLETED' for r in rows)
        current=next((r for r in rows if r.state=='INCOMPLETE'),None)
        set_('mission_state','LEVEL 010 UNLOCKED' if g.invasion.completed and current is None else 'ALL MISSIONS COMPLETED' if current is None else f'MISSION {finished+1:03d} / INCOMPLETE')
        set_('mission_count',f'{finished}/{len(rows)} missions completed' if current is None else f'{current.done}/{current.total} objectives complete')
        self.mission_state.GetTextProperty().SetColor(*rgb('#65d8b6' if current is None else '#e7c777'))
        overlay=paused or weapon_menu or journal_open
        self.clock_panel.SetVisibility(not overlay);self.clock_text.SetVisibility(not overlay)
        if daylight is not None:
            set_('local_clock',f'{daylight.clock} / {daylight.phase} / LAMPS {"ON" if daylight.lamps_on else "OFF"}')
            self.clock_text.GetTextProperty().SetColor(*rgb('#f0ce81' if daylight.lamps_on else '#dbe7eb'))
        for a in self.status_props:a.SetVisibility(not overlay)
        for a in self.toast_props:a.SetVisibility(bool(notice and not overlay))
        if notice:
            set_('toast_title',notice.title);set_('toast_body',notice.body)
            self.toast_accent.GetProperty().SetColor(*rgb(notice.color));self.toast_title.GetTextProperty().SetColor(*rgb(notice.color))
        for a in self.journal_props:a.SetVisibility(journal_open)
        if journal_open:
            set_('journal_summary',f'{finished}/{len(rows)} missions completed  /  {g.credits} CR  /  {g.xp} XP')
            for i,r in enumerate(rows):
                set_('mission_name'+str(i),f'{i+1:03d}  {r.title}')
                set_('mission_flag'+str(i),r.state)
                set_('mission_next'+str(i),f'{r.done}/{r.total}  /  {r.next}')
                self.row_state[i].GetTextProperty().SetColor(*rgb({'COMPLETED':'#65d8b6','INCOMPLETE':'#e7c777','LOCKED':'#a0b0bb'}[r.state]))
            title,hint=detail(g);set_('journal_detail',title);set_('journal_hint',hint)
        w,h=self.window.GetSize();scale=min(w/1280,h/720)
        for a,size in self.texts.values():a.GetTextProperty().SetFontSize(max(8,round(size*scale)))
