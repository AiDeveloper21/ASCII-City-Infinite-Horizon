"""Keyboard input and frame-independent, collision-safe simulation."""
import math
import sys

WINDOW_TITLE = 'ASCII City | Infinite Horizon | High-poly 3D'
VK = {'0':0x30,'1':0x31,'2':0x32,'3':0x33,'4':0x34,'w': 0x57, 'a': 0x41, 's': 0x53, 'd': 0x44,
      'up': 0x26, 'left': 0x25, 'down': 0x28, 'right': 0x27,
      'q': 0x51, 'e': 0x45, 'f': 0x46, 'r': 0x52, 'm': 0x4D, 'h': 0x48, 't': 0x54, 'y': 0x59, 'u': 0x55, 'g': 0x47, 'j': 0x4A, 'k': 0x4B, 'l': 0x4C, 'n': 0x4E, 'space': 0x20, 'shift_l': 0x10, 'escape': 0x1b,
      'f5': 0x74, 'f9': 0x78, 'f10': 0x79, 'f12': 0x7B}

class Keyboard:
    def __init__(self, title=WINDOW_TITLE):
        self.events = set()
        self.title = title
        self.user32 = None
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes
            u = ctypes.WinDLL('user32', use_last_error=True)
            u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
            u.FindWindowW.restype = wintypes.HWND
            u.GetForegroundWindow.argtypes = []
            u.GetForegroundWindow.restype = wintypes.HWND
            u.GetAsyncKeyState.argtypes = [ctypes.c_int]
            u.GetAsyncKeyState.restype = ctypes.c_short
            self.user32 = u
    def down(self, key):
        if key: self.events.add(key.lower())
    def up(self, key):
        if key: self.events.discard(key.lower())
    def clear(self): self.events.clear()
    def held(self):
        if self.user32 is None: return set(self.events)
        hwnd = self.user32.FindWindowW(None, self.title)
        if not hwnd: return set(self.events)
        if self.user32.GetForegroundWindow() != hwnd:
            self.clear(); return set()
        return {key for key, code in VK.items() if self.user32.GetAsyncKeyState(code) & 0x8000}

def advance(game, angle, dt, keys):
    """Split slow frames to avoid collision tunneling; returns angle, checkpoint flag."""
    dt = min(max(dt, 0), .35)
    if getattr(game,"chase_driving",False):
        changed=game.update(dt,keys)
        return game.spy.pursuit.car.heading,changed
    if game.driving.in_car:
        changed=game.update(dt,keys)
        return game.driving.heading,changed
    angle += (int('e' in keys)-int('q' in keys))*1.7*dt
    fw = int(bool({'w','up'}&keys))-int(bool({'s','down'}&keys))
    rt = int(bool({'d','right'}&keys))-int(bool({'a','left'}&keys))
    vec = (fw*math.cos(angle)+rt*math.sin(angle), fw*math.sin(angle)-rt*math.cos(angle))
    steps = max(1, math.ceil(dt/.025))
    checkpoint = False
    for _ in range(steps):
        if game.update(dt/steps, keys, vec): checkpoint = True
    return angle, checkpoint
