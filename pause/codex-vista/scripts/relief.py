"""relief.py OUT: ground and water around Skógafoss as the rules of the current folder make them."""
import sys,json,numpy as np
sys.path.insert(0,"."); from PIL import Image
from worldgen.geo import Grid; from worldgen.compose import package
f=json.load(open("data/scenes/skogafoss/features.json",encoding="utf8")); g=Grid(2048,2.0); H=np.load(sys.argv[2]).astype(np.float32); far=Grid(1025,60.0)
near,run=package.run_water(f,H,g,np.zeros((1025,1025),np.float32),far,np.zeros(H.shape,bool),2.0,print)
r,c=1024,1024; n=130; b=slice(r-60,r+150),slice(c-150,c+80)
def shade(z,wet,lv):
    gy,gx=np.gradient(z,2.0); s=np.clip(0.55+0.45*(gx*0.7+gy*0.7)/np.sqrt(1+gx**2+gy**2)*1.6,0,1)
    im=np.dstack([s*0.85,s*0.9,s*0.75]); im=np.where(wet[...,None],np.dstack([s*0+.15,s*0+.35,s*0+.55]),im)
    k=np.floor(z/5)!=np.floor(np.roll(z,1,0)/5); im[k&~wet]*=0.6; return im
im=np.concatenate([shade(H[b],np.zeros_like(run["wet"][b]),None),shade(near[b],run["wet"][b],run["level"][b])],1)
Image.fromarray((im*255).astype("u1")).resize((im.shape[1]*3,im.shape[0]*3)).save(sys.argv[1])
z=near[b]; d=(run["level"]-near)[run["wet"]]; print("depth",np.percentile(d,(10,50,90,99)).round(2))
d=np.where(run["wet"],run["level"]-near,0); from scipy import ndimage as nd
lab,k=nd.label(d>2.5); 
for i in np.argsort(-nd.sum(np.ones_like(d),lab,np.arange(1,k+1)))[:12]+1:
    m=lab==i; r,c=np.nonzero(m); print("deep",m.sum()*4,"m2 at",round(float(g.x()[c].mean())),round(float(g.y()[r].mean())),"max",d[m].max().round(1),"raw below level",(run["level"]-H)[m].max().round(1))
