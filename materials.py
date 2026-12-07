"""Procedural surface textures and environment illumination; no external assets."""
import functools
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk

def texture(a, srgb=True):
    h,w,c=a.shape
    im=vtk.vtkImageData();im.SetDimensions(w,h,1)
    im.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(a.reshape(-1,c)),deep=True))
    t=vtk.vtkTexture();t.SetInputData(im);t.SetColorModeToDirectScalars();t.InterpolateOn();t.MipmapOn();t.RepeatOn();t.SetUseSRGBColorSpace(srgb)
    return t

@functools.lru_cache(maxsize=32)
def surface(kind,repeat=1):
    n=512;rng=np.random.default_rng(45);y,x=np.mgrid[:n,:n]/n
    # Multiple scales of variation and fine grain; generated repeatable surfaces.
    grain=rng.normal(0,1,(n,n))
    def noise(k):
        a=rng.uniform(-1,1,(k,k));u=x*k;v=y*k;i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
        u=u*u*(3-2*u);v=v*v*(3-2*v)
        return (1-v)*((1-u)*a[j%k,i%k]+u*a[j%k,(i+1)%k])+v*((1-u)*a[(j+1)%k,i%k]+u*a[(j+1)%k,(i+1)%k])
    broad=.50*noise(8)+.32*noise(24)+.18*noise(64)
    if kind=='asphalt':
        v=.78+.09*broad+.085*grain;v-=.18*(rng.random((n,n))<.045);v+=.14*(rng.random((n,n))<.035)
    elif kind=='concrete':v=.89+.065*broad+.045*grain-.16*(rng.random((n,n))<.018)
    elif kind=='wood':v=.85+.10*np.sin(2*np.pi*(45*y+1.5*np.sin(2*np.pi*x)))+.04*grain
    elif kind=='fabric':v=.91+.04*np.sin(2*np.pi*96*x)*np.sin(2*np.pi*96*y)+.028*grain
    elif kind=='grass':v=.77+.13*broad+.09*grain+.08*np.sin(2*np.pi*60*x)*np.cos(2*np.pi*45*y)
    else:v=.94+.03*grain+.025*broad
    # Bake repeated tiling into texture (cube UV coordinates are per face).
    # Surface noise remains seamless and is mipmapped for distance.
    a=np.uint8(np.clip(v,0,1)*255);return texture(np.stack([a,a,a],axis=-1))

@functools.lru_cache(maxsize=1)
def sky_environment():
    # Linear floating-point equirectangular sky with warm sun and cloud variations.
    h,w=256,512;y,x=np.mgrid[:h,:w];lat=(y/(h-1)-.5)*np.pi;lon=x/w*2*np.pi
    z=np.sin(lat);sky=np.maximum(z,0);ground=np.maximum(-z,0)
    a=np.stack([.48+.12*sky-.31*ground,.60+.15*sky-.38*ground,.76+.12*sky-.49*ground],axis=-1)
    cloud=np.maximum(0,np.sin(lon*7+lat*10)*np.sin(lon*3-lat*17)-.28)*np.exp(-((z-.28)/.25)**2)
    a+=cloud[...,None]*.43
    sun=np.exp(-((np.arctan2(np.sin(lon-3.9),np.cos(lon-3.9)))**2+(lat-.68)**2)/.018)
    a+=sun[...,None]*np.array([1.6,1.5,1.3]);return texture(a.astype(np.float32),False)

ASPHALT={'#35414a','#626b70'}
GRASS={'#748a6e','#77996f'}
WOOD={'#b78f66','#b6926d','#c39e78','#b4855a','#80614d','#b18c68'}
FABRIC={'#254f48','#29323b','#243c63','#1d2c42','#745237','#92704b','#39434b','#527d98','#416c68'}
GLASS={'#263f54','#405f73','#3a586d','#294b59','#2e4a54'}
METAL={'#b6c2cb','#7c8992','#a8b5b7','#59656b'}

def apply(a,source,c,shiny):
    p=a.GetProperty();p.SetInterpolationToPBR();p.SetRoughness(.68);p.SetMetallic(0)
    if not isinstance(c,str):return
    c=c.lower();kind=None;repeat=1
    if c in GLASS:p.SetRoughness(.24);p.SetMetallic(.08)
    elif c in METAL:p.SetMetallic(.82);p.SetRoughness(.30)
    elif shiny>=.55:
        p.SetMetallic(.22);p.SetRoughness(.25)
        if hasattr(p,'SetCoatStrength'):p.SetCoatStrength(.65);p.SetCoatRoughness(.13)
    elif c in ASPHALT:kind='asphalt';p.SetRoughness(.94)
    elif c in GRASS:kind='grass';p.SetRoughness(.99)
    elif c in WOOD:kind='wood';p.SetRoughness(.65)
    elif c in FABRIC:kind='fabric';p.SetRoughness(.88)
    elif isinstance(source,vtk.vtkCubeSource) and max(source.GetXLength(),source.GetYLength(),source.GetZLength())>1.8:kind='concrete';p.SetRoughness(.87)
    if kind and isinstance(source,(vtk.vtkCubeSource,vtk.vtkSphereSource)):
        if isinstance(source,vtk.vtkCubeSource):repeat=min(4,max(1,int(max(source.GetXLength(),source.GetYLength(),source.GetZLength())/4)))
        p.SetBaseColorTexture(surface(kind,repeat))
