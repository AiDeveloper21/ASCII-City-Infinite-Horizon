"""Desktop account screen and high-poly 3D game loop."""
import math, time, tkinter as tk
import sys
from pathlib import Path
from tkinter import messagebox
from storage import Store
from game import Game, TARGETS


def authenticate(store):
    root=tk.Tk();root.title('Infinite Horizon - Player access');root.configure(bg='#101c27')
    sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
    width=min(850,max(420,sw-40));height=min(650,max(360,sh-100))
    root.geometry(f'{width}x{height}+{max(0,(sw-width)//2)}+{max(0,(sh-height)//2)}')
    root.minsize(min(width,720 if width>=720 else 420),min(height,390))
    result=[];register=False
    def build():
        for w in root.winfo_children():w.destroy()
        if width>=720:
            left=tk.Canvas(root,width=260,bg='#203f4b',highlightthickness=0);left.pack(side='left',fill='y')
            left.create_rectangle(0,0,260,7,fill='#65d8b6',outline='')
            for x,y,w,h in [(0,337,63,173),(64,285,62,225),(129,366,56,144),(188,251,49,259),(240,315,46,195)]:
                left.create_rectangle(x,y,x+w,800,fill='#19313e',outline='')
                for yy in range(y+12,790,23):
                    for xx in range(x+9,x+w-8,16):left.create_rectangle(xx,yy,xx+6,yy+8,fill='#34545c',outline='')
            left.create_text(24,45,text='EARTH / SECTOR 001',anchor='nw',fill='#80ddc3',font=('Segoe UI',10,'bold'))
            left.create_text(24,94,text='ASCII\nCITY',anchor='nw',fill='#f3f6f6',font=('Segoe UI',32,'bold'))
            left.create_text(24,260,text='INFINITE HORIZON',anchor='nw',fill='#d9e7ea',font=('Segoe UI',10,'bold'))
            left.create_text(24,290,text='V19 / SECRET APPOINTMENT',anchor='nw',fill='#80ddc3',font=('Segoe UI',10,'bold'))
        form=tk.Frame(root,bg='#101c27',padx=20,pady=12);form.pack(side='left',fill='both',expand=True)
        # The action bar is allocated first and stays visible even at high DPI.
        actions=tk.Frame(form,bg='#101c27');actions.pack(side='bottom',fill='x')
        body=tk.Frame(form,bg='#101c27');body.pack(fill='both',expand=True)
        canvas=tk.Canvas(body,bg='#101c27',highlightthickness=0);scroll=tk.Scrollbar(body,orient='vertical',command=canvas.yview)
        scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True);canvas.configure(yscrollcommand=scroll.set)
        content=tk.Frame(canvas,bg='#101c27',padx=4,pady=4);item=canvas.create_window((0,0),window=content,anchor='nw')
        content.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(item,width=e.width))
        canvas.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-1 if e.delta>0 else 1,'units'))
        def label(parent,text,size=11,color='#e7edf1',bold=False):
            return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),fg=color,bg='#101c27',anchor='w',justify='left')
        label(content,'PLAYER ACCESS',10,'#65d8b6',True).pack(fill='x',pady=(0,4))
        label(content,'Create account' if register else 'Welcome back',22,bold=True).pack(fill='x')
        label(content,'Local profile and saved missions',10,'#9bb4c0').pack(fill='x',pady=(2,9))
        fields=[]
        for title in (['Username','Password','Confirm password'] if register else ['Username','Password']):
            label(content,title,10,'#aabcc9',True).pack(fill='x');e=tk.Entry(content,font=('Segoe UI',12),show='*' if title!='Username' else '',relief='flat',bg='#263a47',fg='#f5f8f9',insertbackground='white',highlightthickness=1,highlightbackground='#39535f',highlightcolor='#65d8b6');e.pack(fill='x',ipady=5,pady=(2,6));fields.append(e)
            def reveal(event,entry=e):
                canvas.update_idletasks();total=max(1,content.winfo_height());top=canvas.canvasy(0);bottom=top+canvas.winfo_height();y=entry.winfo_y();h=entry.winfo_height()
                if y<top:canvas.yview_moveto(y/total)
                elif y+h>bottom:canvas.yview_moveto(max(0,(y+h-canvas.winfo_height()+4)/total))
            e.bind('<FocusIn>',reveal)
        if register:label(content,'Username: 3-24 letters, numbers or underscores.\nPassword: at least 8 characters.',9,'#9bb4c0').pack(fill='x',pady=4)
        err=label(actions,'',10,'#ffb6aa');err.configure(wraplength=360);err.pack(fill='x')
        def submit(event=None):
            try:
                u,p=[e.get() for e in fields[:2]]
                if register and p!=fields[2].get():raise ValueError('Passwords do not match.')
                result.append(store.register(u,p) if register else store.login(u,p));root.destroy()
            except Exception as exc:err.configure(text=str(exc))
        def flip():
            nonlocal register
            register=not register;build()
        tk.Button(actions,text='CREATE ACCOUNT' if register else 'SIGN IN',command=submit,bg='#65d8b6',fg='#132b28',font=('Segoe UI',12,'bold'),relief='flat',pady=7).pack(fill='x',pady=(4,5))
        tk.Button(actions,text='Already registered? Sign in' if register else 'New player? REGISTER',command=flip,bg='#263a47',fg='white',font=('Segoe UI',10,'bold'),relief='flat',pady=4).pack(fill='x')
        label(actions,'Enter: submit     Esc: close game',9,'#9bb4c0').pack(fill='x',pady=(5,0))
        fields[0].focus_set();root.bind('<Return>',submit);root.bind('<Escape>',lambda e:root.destroy())
    build();root.mainloop();return result[0] if result else None


def play(store,account):
    import vtk
    from graphics import Scene
    from controls import Keyboard, WINDOW_TITLE, advance
    from navigation import menu_choice
    from display_settings import choose_display
    from audio import Audio
    settings=choose_display()
    if settings is None:return False
    size,quality,fullscreen=settings
    g=Game(store.load(account[0]))
    window=vtk.vtkRenderWindow();window.SetWindowName(WINDOW_TITLE)
    window.SetSize(*size);window.SetMultiSamples(0)
    if fullscreen:window.SetFullScreen(True)
    scene=Scene(window,g,quality);scene.weapon_menu=False;scene.journal_open=False
    ir=vtk.vtkRenderWindowInteractor();ir.SetRenderWindow(window)
    ir.SetInteractorStyle(None)  # no default VTK shortcuts or camera handlers
    keyboard=Keyboard();last=time.monotonic();saved=last
    audio=Audio();status='Welcome, '+account[1];logout=False;closed=False;previous=set();pending=set()
    def save():
        nonlocal saved,status
        try:store.save(account[0],g.snapshot());saved=time.monotonic();status='Progress saved  /  '+time.strftime('%H:%M:%S');return True
        except Exception as e:status='Save failed: '+str(e);return False
    def keydown(o,e):
        k=(o.GetKeySym() or '').lower()
        if k not in keyboard.events and k in ('escape','f5','f9','f10','f12','f','r','m','h','g','j','k','l','n','0','1','2','3','4'):pending.add(k)
        keyboard.down(k)
    def keyup(o,e):keyboard.up(o.GetKeySym())
    def click(o,e):
        if scene.weapon_menu:
            x,y=o.GetEventPosition();w,h=window.GetSize()
            if w and h:
                i=menu_choice(x/w,y/h)
                if i is not None:pending.add('0' if i==-1 else str(i+1))
    def exit_event(o,e):
        nonlocal closed
        closed=True;keyboard.clear();o.SetDone(True)
    ir.AddObserver('KeyPressEvent',keydown);ir.AddObserver('KeyReleaseEvent',keyup)
    ir.AddObserver('LeaveEvent',lambda o,e:keyboard.clear())
    ir.AddObserver('ExitEvent',exit_event);ir.AddObserver('LeftButtonPressEvent',click)
    try:
        ir.Initialize();scene.draw(g,status);last=time.monotonic()
        # Explicit desktop event pump: movement no longer depends on VTK timers.
        while not closed and not logout and not ir.GetDone():
            frame_start=time.monotonic();ir.ProcessEvents()
            if closed or ir.GetDone():break
            keys=keyboard.held();pressed=(keys-previous)|pending;pending.clear();previous=keys.copy()
            if 'f9' in pressed:
                if save():closed=True;break
                scene.paused=True;scene.weapon_menu=False;scene.journal_open=False
            if 'f10' in pressed:
                if save():logout=True;break
                scene.paused=True;scene.weapon_menu=False;scene.journal_open=False
            if 'escape' in pressed:
                if scene.journal_open:scene.journal_open=False
                elif scene.weapon_menu:scene.weapon_menu=False
                else:scene.paused=not scene.paused;save()
            if 'n' in pressed and not scene.paused and not scene.weapon_menu:
                scene.journal_open=not scene.journal_open
            if 'k' in pressed and g.horror_active and not scene.paused and not scene.journal_open:
                scene.weapon_menu=not scene.weapon_menu
            if scene.weapon_menu:
                if '0' in pressed:
                    g.horror.weapon_route=None;scene.weapon_menu=False;save();status='Weapon route cancelled'
                else:
                    for i in range(4):
                        if str(i+1) in pressed:
                            g.select_weapon(i);message=g.horror.event;g.horror.event='';scene.weapon_menu=False;save();status=message;break
                # Consume menu keys: do not move/fire or select a second time this frame.
                keys=set();pressed=set()

            if 'l' in pressed and not scene.paused and not scene.journal_open and g.toggle_weapon_path():
                save();status=g.horror.event;g.horror.event=''
            if 'f5' in pressed:save()
            if 'm' in pressed:status=audio.toggle()
            if 'h' in pressed and g.driving.in_car and not scene.paused:audio.effect('horn')
            if 'f12' in pressed:
                folder=store.path.parent/'Screenshots';folder.mkdir(exist_ok=True)
                path=folder/(time.strftime('%Y%m%d-%H%M%S')+'.png')
                capture=vtk.vtkWindowToImageFilter();capture.SetInput(window);capture.ReadFrontBufferOn();capture.Update()
                writer=vtk.vtkPNGWriter();writer.SetFileName(str(path));writer.SetInputConnection(capture.GetOutputPort());writer.Write();status='Screenshot saved / '+path.name
            now=time.monotonic();dt=now-last;last=now
            if not scene.paused and not scene.weapon_menu and not scene.journal_open:
                if 'f' in pressed:
                    was_campus=g.driving.campus;was_car=g.driving.in_car;was_room=g.room;was_courier=g.courier.completed;was_hunt=g.hunt.completed;was_horror=g.horror.completed;was_agency=g.agency.completed;was_spy=g.spy.completed;was_mansion=g.mansion.completed;was_invasion=g.invasion.completed
                    if g.interact():
                        if was_room!=g.room:scene.angle=g.facing
                        elif g.chase_driving:scene.angle=g.spy.pursuit.car.heading
                        elif g.driving.in_car:scene.angle=g.driving.heading
                        elif was_campus and not g.driving.campus:scene.angle=math.pi
                        audio.effect('success' if (g.courier.completed and not was_courier) or (g.hunt.completed and not was_hunt) or (g.horror.completed and not was_horror) or (g.agency.completed and not was_agency) or (g.spy.completed and not was_spy) or (g.mansion.completed and not was_mansion) or (g.invasion.completed and not was_invasion) else 'exit' if (was_campus and not g.driving.campus) or (was_room and not g.room) else 'checkpoint' if g.dialogue_until>g.elapsed else 'door')
                        save()
                        if was_campus and not g.driving.campus:status='Returned to the city'
                        elif was_car and not g.driving.in_car:status='Follow green EXIT marker'
                        elif g.interaction_message:status=g.interaction_message
                if 'r' in pressed and g.retry():scene.angle=g.spy.pursuit.car.heading if g.chase_driving else g.facing if g.room else g.driving.heading;audio.effect('retry');save()
                if 'j' in pressed and g.request_hospital():save()
                for i in range(4):
                    if str(i+1) in pressed and g.horror_active:g.select_weapon(i);save()
                if 'g' in pressed:
                    if g.capture_ghost():audio.effect('ghost_capture');save()
                    if g.active_hunt.event:status=g.active_hunt.event;g.active_hunt.event=''
                old_shots=g.active_hunt.shots;old_invasion_shots=g.invasion.shots;old_mansion_shots=g.mansion.shots;old_health=g.health;old_room=g.room
                old_damage=g.driving.damage;old_stage=g.stage;old_drive_stage=g.driving.stage;old_respawn=g.mansion.respawn_notice
                scene.angle,checkpoint=advance(g,scene.angle,dt,keys)
                if old_room!=g.room or g.mansion.respawn_notice>old_respawn:scene.angle=g.facing
                if g.active_hunt.shots>old_shots:audio.effect('laser_'+str(g.horror.shot_weapon+1) if g.horror_active else 'ghost_pulse')
                if g.invasion.shots>old_invasion_shots:audio.effect('laser_'+str(g.horror.arsenal.selected+1))
                if g.mansion.shots>old_mansion_shots:audio.effect('melee_'+g.mansion.action)
                if g.health<old_health:audio.effect('spectral_hit' if g.horror_active else 'collision')
                if g.active_hunt.event:status=g.active_hunt.event;g.active_hunt.event=''
                if g.driving.damage>old_damage:audio.effect('collision')
                if checkpoint:
                    audio.effect('success' if (old_stage<5 and g.completed) or (old_drive_stage<4 and g.driving.stage==4) else 'checkpoint')
                    save()
            audio.update(g,scene.paused or scene.weapon_menu or scene.journal_open)
            if now-saved>5:save()
            if g.target is not None:
                tx,ty=g.target;bearing=(math.atan2(ty-g.y,tx-g.x)-scene.angle+math.pi)%(2*math.pi)-math.pi
                direction='FORWARD' if abs(bearing)<math.pi/4 else 'BEHIND' if abs(bearing)>3*math.pi/4 else 'LEFT' if bearing>0 else 'RIGHT'
                nav='TARGET '+direction+'  /  '+status
            else:nav=status
            scene.draw(g,nav)
            time.sleep(max(0,1/30-(time.monotonic()-frame_start)))
    finally:
        audio.close();save();window.Finalize()
    return logout and not closed


def main():
    if sys.platform=="win32":
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:pass
    try:import vtk;import numpy
    except ImportError:
        root=tk.Tk();root.withdraw();messagebox.showerror('Graphics library missing','Run Install_Dependencies.bat first, then launch the game again.');root.destroy();return
    store=Store()
    try:
        while True:
            account=authenticate(store)
            if not account or not play(store,account):break
    except Exception as exc:
        root=tk.Tk();root.withdraw();messagebox.showerror('Game error',str(exc));root.destroy()
    finally:store.close()

if __name__=='__main__':main()
