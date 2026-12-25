"""Curtain 26 m wide, 57 m high as seen from the front, from the pattern."""
import numpy as np, sys
from PIL import Image
from scipy import ndimage
OUT="C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/"
z=np.load(OUT+"f.npz"); d,l=z["d"],z["l"]; N=d.shape[0]; WIDE,LONG=16.,2.
W,H=1000,1900; DROP=57.
x=(np.arange(W)+.5)/W*30-15; y=(np.arange(H)+.5)/H*DROP
vt=17.; t=vt/9.81*np.arccosh(np.exp(9.81*(y+.08)/vt**2))
X,T=np.meshgrid(x,t); Y=np.broadcast_to(y[:,None],X.shape)
def tex(a,u,v): return ndimage.map_coordinates(a,[(v%1)*N,(u%1)*N],order=1,mode="wrap")
rng=np.random.default_rng(5)
px=np.linspace(-20,20,400); g=lambda s:ndimage.gaussian_filter1d(rng.normal(0,1,400),s)*np.sqrt(2*np.sqrt(np.pi)*s)
prof=np.interp(x,px,g(14)*.5+g(5)*.45+g(2)*.2)
edge=np.clip((13-np.abs(x))/2.0,0,1)
amount=np.clip(1.0+.45*prof,0.1,2)*edge
col=np.array([.045,.042,.035])[None,None]*np.ones((H,W,3))*(1+.5*ndimage.gaussian_filter(rng.normal(0,1,(H,W)),(14,5))[...,None]*8)
age=np.clip(T/3.2,0,1)
for k,(ox,ot,ws) in enumerate(((.37,.21,1.25),(.71,.63,1.0),(.05,.0,.85))):
    u=X/WIDE*ws+ox; v=T/LONG+ot
    a=tex(d,u,v); s=tex(l,u,v)
    dens=amount[None]*(a*1.5+.04+.8*age**2)-0.62
    al=1-np.exp(-np.clip(dens,0,9)*1.0)
    b=np.clip(s*(1-.5*age**2)+.45*age**2,0,1.15)*(.62+.19*k)
    col=col*(1-al[...,None])+(b[...,None]*np.array([.93,.97,1.0]))*al[...,None]
im=np.clip(col*.98,0,1)
im=im**(1/2.2)
im=Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8)); im.save(OUT+"m.png")
sm=im.resize((250,475),Image.LANCZOS)
s=Image.new("RGB",(1000+640,950)); s.paste(im.crop((0,950,1000,1900)),(0,0)); s.paste(im.resize((500,950),Image.LANCZOS),(1000,0)); s.paste(sm.resize((125,237),Image.LANCZOS),(1510,0)); s.save(OUT+"mock.png")
