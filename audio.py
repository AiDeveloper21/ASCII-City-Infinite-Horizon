"""Optional layered SDL audio; standard-library Windows WAV playback fallback."""
import sys,time,wave
from pathlib import Path
ROOT=Path(__file__).parent/'sounds'

class MixerBackend:
    def __init__(self):
        import pygame
        self.mixer=pygame.mixer
        self.mixer.init(frequency=22050,size=-16,channels=1,buffer=512)
        self.sounds={p.stem:self.mixer.Sound(str(p)) for p in ROOT.glob('*.wav')}
        self.mixer.set_num_channels(4);self.loop=self.mixer.Channel(0);self.fx=self.mixer.Channel(1);self.steps=self.mixer.Channel(2)
        self.current=None
    def bed(self,name):
        if name==self.current:return
        self.current=name;self.loop.stop()
        if name:self.loop.play(self.sounds[name],loops=-1)
    def effect(self,name):
        (self.steps if name.startswith('step') else self.fx).play(self.sounds[name])
    def stop(self):
        for c in (self.loop,self.fx,self.steps):c.stop()
        self.current=None
    def close(self):self.stop();self.mixer.quit()

class WindowsBackend:
    # winsound has a single playback stream. Brief cues interrupt the loop;
    # the engine/ambient sound resumes automatically when the cue ends.
    def __init__(self):
        import winsound
        self.ws=winsound;self.current=None;self.until=0.;self.priority=0
        self.durations={}
        for p in ROOT.glob('*.wav'):
            with wave.open(str(p),'rb') as f:self.durations[p.stem]=f.getnframes()/f.getframerate()
    def play(self,name,loop=False):
        flags=self.ws.SND_FILENAME|self.ws.SND_ASYNC|self.ws.SND_NODEFAULT
        if loop:flags|=self.ws.SND_LOOP
        self.ws.PlaySound(str(ROOT/(name+'.wav')),flags)
    def bed(self,name):
        if time.monotonic()<self.until:return
        if self.current==name:return
        self.current=name
        if name:self.play(name,True)
        else:self.ws.PlaySound(None,0)
    def effect(self,name):
        priority=0 if name.startswith('step') else 2 if name in ('success','collision','exit') else 1
        if time.monotonic()<self.until and priority<self.priority:return
        self.play(name);self.current=None;self.priority=priority;self.until=time.monotonic()+self.durations[name]
    def stop(self):self.ws.PlaySound(None,0);self.current=None;self.until=0.
    def close(self):self.stop()

class Audio:
    def __init__(self,backend=None):
        self.backend=backend;self.muted=False;self.last_step=0.;self.step_index=0
        if backend is None:
            try:self.backend=MixerBackend()
            except Exception:
                if sys.platform=='win32':
                    try:self.backend=WindowsBackend()
                    except Exception:pass
    @property
    def available(self):return self.backend is not None
    def call(self,method,*args):
        if self.backend is not None:
            try:getattr(self.backend,method)(*args)
            except Exception:
                # Audio hardware failure must not close the game.
                try:self.backend.close()
                except Exception:pass
                self.backend=None
    def toggle(self):
        self.muted=not self.muted
        if self.muted:self.call('stop')
        return 'Sound muted' if self.muted else 'Sound on' if self.available else 'Sound device unavailable'
    def effect(self,name):
        if not self.muted:self.call('effect',name)
    def update(self,g,paused=False,active=True):
        if self.muted or paused or not active:
            self.call('stop');return
        v=g.driving
        if getattr(g,'room',None)=='intercity_train':self.call('bed','train');return
        if getattr(g,'chase_driving',False):
            c=g.spy.pursuit;self.call('bed','idle' if c.cleared else 'pursuit');return
        if v.in_car:
            speed=abs(v.speed);self.call('bed','idle' if speed<.12 else 'engine_low' if speed<1.9 else 'engine_high')
        else:
            self.call('bed','nightfall' if getattr(g,'horror_active',False) and g.horror.ghost else 'ambient')
            if g.moving and g.elapsed-self.last_step>=.34:
                self.step_index=1-self.step_index;self.effect('step'+str(self.step_index+1));self.last_step=g.elapsed
    def close(self):self.call('close')
