"""Display presets and a monitor-safe window sizing policy."""
PRESETS={'HD (1280 x 720)':(1280,720),'Full HD (1920 x 1080)':(1920,1080),'QHD (2560 x 1440)':(2560,1440),'4K UHD (3840 x 2160)':(3840,2160)}

def fit_window(requested, screen, fullscreen=False):
    w,h=requested;sw,sh=screen
    if fullscreen and (w,h)==(sw,sh):return w,h
    factor=min(1,(sw-32)/w,(sh-92)/h)
    return max(320,int(w*factor)),max(240,int(h*factor))

def choose_display():
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk();root.title('Infinite Horizon - Graphics settings');root.geometry('480x365');root.configure(bg='#152531');root.resizable(False,False)
    screen=(root.winfo_screenwidth(),root.winfo_screenheight());out=[]
    tk.Label(root,text='GRAPHICS SETTINGS',bg='#152531',fg='white',font=('Segoe UI',19,'bold')).pack(pady=(23,10))
    tk.Label(root,text=f'Detected desktop: {screen[0]} x {screen[1]}',bg='#152531',fg='#aacbc9').pack()
    res=tk.StringVar(value='HD (1280 x 720)');quality=tk.StringVar(value='Balanced');full=tk.BooleanVar(value=False)
    tk.Label(root,text='Resolution',bg='#152531',fg='white').pack(pady=(15,3));ttk.Combobox(root,textvariable=res,values=list(PRESETS),state='readonly',width=30).pack()
    tk.Label(root,text='Lighting quality',bg='#152531',fg='white').pack(pady=(13,3));ttk.Combobox(root,textvariable=quality,values=['Balanced','Ultra (ambient occlusion)'],state='readonly',width=30).pack()
    tk.Checkbutton(root,text='Native fullscreen (uses your monitor resolution)',variable=full,bg='#152531',fg='white',selectcolor='#263945',activebackground='#152531',activeforeground='white').pack(pady=12)
    status=tk.Label(root,text='',bg='#152531',fg='#e4cf9c',wraplength=410);status.pack()
    def update(*_):
        wanted=PRESETS[res.get()];actual=screen if full.get() else fit_window(wanted,screen)
        status.configure(text=f'Actual target: {actual[0]} x {actual[1]}. '+('4K requires a 4K display in fullscreen.' if actual!=wanted else ''))
    for v in (res,quality,full):v.trace_add('write',update)
    update()
    def submit():
        out.append((screen if full.get() else fit_window(PRESETS[res.get()],screen), 'ultra' if quality.get().startswith('Ultra') else 'balanced',full.get()));root.destroy()
    tk.Button(root,text='START GAME',command=submit,bg='#86d5b7',fg='#132b28',width=30,font=('Segoe UI',11,'bold')).pack(pady=13)
    root.bind('<Escape>',lambda e:root.destroy());root.mainloop();return out[0] if out else None
