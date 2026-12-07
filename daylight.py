"""Local computer clock, outdoor lighting and automatic streetlights.

The clock is independent of simulation time, pause, and save files.
"""
from dataclasses import dataclass
from datetime import datetime
import math


def mix(a,b,t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


@dataclass(frozen=True)
class Daylight:
    clock: str
    phase: str
    sun: float
    lamps_on: bool
    lower: tuple
    upper: tuple
    color: tuple


def local_daylight(now=None):
    now=datetime.now() if now is None else now
    h=now.hour+now.minute/60+now.second/3600
    if 6<=h<7:
        phase='DAWN';sun=h-6
    elif 7<=h<18:
        phase='DAY';sun=1.
    elif 18<=h<19:
        phase='DUSK';sun=19-h
    else:
        phase='NIGHT';sun=0.
    # Smooth daylight transition; no dependence on game speed.
    sun=sun*sun*(3-2*sun)
    lower=mix((.045,.075,.145),(.553,.694,.769),sun)
    upper=mix((.008,.020,.065),(.835,.882,.898),sun)
    twilight=4*sun*(1-sun)
    lower=mix(lower,(.53,.24,.16),twilight*.48)
    color=mix((.48,.61,1.),(1.,.94,.835),sun)
    return Daylight(now.strftime('%H:%M'),phase,sun,h>=18.5 or h<6.5,lower,upper,color)


@dataclass
class StreetLamp:
    head: tuple
    bulb: object

    def set_on(self,on):
        p=self.bulb.GetProperty()
        # Unlit bulb is ordinary grey glass; illuminated bulb is warm emissive.
        p.SetColor(*( (1.,.86,.55) if on else (.55,.56,.53) ))
        p.SetLighting(not on)
        if hasattr(p,'SetEmissiveFactor'):
            p.SetEmissiveFactor(*( (1.,.72,.28) if on else (0.,0.,0.) ))


def add_streetlamp(renderer,lamps,x,y,height=2.7,dx=0.,dy=-.38):
    # Local import avoids graphics/daylight import cycle.
    from graphics import box,cylinder,tube,sphere
    cylinder(renderer,(x,y,height/2),.045,height,'#59656b',20)
    tube(renderer,(x,y,height-.05),(x+dx,y+dy,height+.04),.045,'#59656b',16)
    hx,hy=x+dx,y+dy
    box(renderer,(hx,hy,height+.04),(.32,.44,.10),'#53616b')
    bulb=sphere(renderer,(hx,hy,height-.035),(.125,.18,.055),'#eee2b7',20)
    if lamps is not None:lamps.append(StreetLamp((hx,hy,height-.07),bulb))
    return bulb


class EnvironmentLighting:
    """Use a small pool of real nearby spotlights, not one GPU light per pole."""
    def __init__(self,renderer,lamps,base_lights,clock=None,max_lights=4):
        import vtk
        self.renderer=renderer;self.lamps=lamps;self.base=base_lights
        self.clock=clock or datetime.now;self.current=local_daylight(self.clock())
        self.previous=None;self.active_heads=None;self.spots=[]
        for _ in range(max_lights):
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.PositionalOn()
            light.SetColor(1.,.81,.53);light.SetConeAngle(68);light.SetExponent(1.5)
            light.SetAttenuationValues(.55,.07,.095);light.SetIntensity(2.4);light.SwitchOff()
            renderer.AddLight(light);self.spots.append(light)

    def update(self,x,y,indoor=False,haunted=False):
        s=self.current=local_daylight(self.clock())
        mode='haunted' if haunted else 'indoor' if indoor else 'outside'
        key=(mode,s.phase,s.clock,s.lamps_on)
        if key!=self.previous:
            self.previous=key
            if mode=='haunted':
                self.renderer.SetUseImageBasedLighting(False)
                self.renderer.SetBackground(.063,.09,.133);self.renderer.SetBackground2(.204,.251,.322)
                colors=[(1.,.94,.835),(.816,.898,1.),(.831,.871,.839)];intensities=(.70,.24,.13)
            elif mode=='indoor':
                self.renderer.SetUseImageBasedLighting(True)
                self.renderer.SetBackground(.553,.694,.769);self.renderer.SetBackground2(.835,.882,.898)
                colors=[(1.,.94,.835),(.816,.898,1.),(.831,.871,.839)];intensities=(1.4,.30,.12)
            else:
                self.renderer.SetUseImageBasedLighting(s.sun>=.85)
                self.renderer.SetBackground(*s.lower);self.renderer.SetBackground2(*s.upper)
                colors=[s.color,(.58+.236*s.sun,.70+.198*s.sun,1.),(.63,.72,.89)]
                intensities=(.26+1.14*s.sun,.20+.10*s.sun,.10+.02*s.sun)
            for l,c,i in zip(self.base,colors,intensities):l.SetColor(*c);l.SetIntensity(i)
            for lamp in self.lamps:lamp.set_on(s.lamps_on)
        heads=tuple(l.head for l in sorted(self.lamps,key=lambda l:math.hypot(l.head[0]-x,l.head[1]-y))[:len(self.spots)] if math.hypot(l.head[0]-x,l.head[1]-y)<15) if mode=='outside' and s.lamps_on else ()
        if heads!=self.active_heads:
            self.active_heads=heads
            for i,l in enumerate(self.spots):
                if i<len(heads):
                    hx,hy,hz=heads[i];l.SetPosition(hx,hy,hz);l.SetFocalPoint(hx,hy,0.);l.SwitchOn()
                else:l.SwitchOff()
        return s
