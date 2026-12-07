"""Create original, royalty-free synthesized WAV effects using NumPy."""
from pathlib import Path
import numpy as np
import wave
RATE=22050
ROOT=Path(__file__).parent/'sounds';ROOT.mkdir(exist_ok=True)
rng=np.random.default_rng(831)
def save(name,x):
    x=np.asarray(x);x=np.clip(x,-.95,.95)
    with wave.open(str(ROOT/(name+'.wav')),'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','not compressed'));f.writeframes((x*32767).astype('<i2').tobytes())
def t(d):return np.arange(round(RATE*d))/RATE
def tone(freq,d):
    a=t(d);return np.sin(2*np.pi*freq*a)*np.minimum(1,a/.015)*np.minimum(1,(d-a)/.05)*np.exp(-a*2)
def sequence(name,notes):
    save(name,np.concatenate([.23*tone(f,d) for f,d in notes]))
for name,f in [('idle',48),('engine_low',75),('engine_high',116)]:
    a=t(1);phase=2*np.pi*f*a+.12*np.sin(2*np.pi*4*a)
    save(name,.13*np.sin(phase)+.075*np.sin(2*phase)+.04*np.sin(3*phase)+.024*np.sin(5*phase))
a=t(2);save('ambient',.018*np.sin(2*np.pi*55*a)+.013*np.sin(2*np.pi*83*a)+.009*np.sin(2*np.pi*109*a)*(1+.3*np.cos(2*np.pi*a)))
for i in (1,2):
    a=t(.13);n=rng.normal(0,1,len(a));smooth=np.convolve(n,np.ones(9)/9,mode='same');save('step'+str(i),(.22*smooth+.13*np.sin(2*np.pi*(75+i*13)*a))*np.exp(-a*30)*np.minimum(1,a/.007))
a=t(.24);save('collision',(.25*rng.uniform(-1,1,len(a))+.28*np.sin(2*np.pi*(100*a-120*a*a)))*np.exp(-a*15)*np.minimum(1,a/.006))
a=t(.22);save('door',(.22*np.sin(2*np.pi*115*a)+.17*rng.uniform(-1,1,len(a)))*np.exp(-a*22)*np.minimum(1,a/.008))
sequence('checkpoint',[(660,.10),(880,.15)]);sequence('success',[(523,.13),(659,.13),(784,.13),(1047,.35)])
sequence('retry',[(440,.12),(330,.15)]);sequence('exit',[(523,.12),(784,.20)])
sequence('horn',[(370,.28)]);sequence('brake',[(220,.12)])
