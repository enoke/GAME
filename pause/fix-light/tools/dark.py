import sys,re,types,numpy as np
sys.path.insert(0,"C:/Users/enoke/Desktop/Program/GAME")
from worldgen import film
from pathlib import Path
src=Path(film.__file__).read_text(encoding="utf-8").replace("from .config","from worldgen.config").replace("from .region","from worldgen.region")
a='''    deep_blue = np.clip(more / np.maximum(blue, 1e-9) / 0.5, 0, 1)
'''
b='''    # The pale sky low over the horizon is brighter than that and stays blue.
    pale = np.clip(more / np.maximum(blue, 1e-9) / 0.1, 0, 1) * (1 - deep_blue) * np.clip((red / np.maximum(green, 1e-9) - 0.45) / 0.25, 0, 1)
'''
assert src.count(a)==1 and src.count(b)==1
if a in src:
    new=src.replace(a,a+'''    # Asphalt under trees has a third more blue than green, as pale skies have, but no sky by day is as dark.
    deep_blue = deep_blue * (1 - np.clip((0.12 - green) / 0.06, 0, 1) * np.clip((0.55 - more / np.maximum(blue, 1e-9)) / 0.15, 0, 1))
''')
Path(sys.argv[1]).write_text(new,encoding="utf-8")
m=types.ModuleType("n"); m.__dict__["__file__"]=film.__file__; exec(compile(new,"n","exec"),m.__dict__)
def s(p): return np.where(p<=0.0031308,p*12.92,1.055*p**(1/2.4)-0.055)*255
def lin(c): c=np.asarray(c)/255; return np.where(c<=0.04045,c/12.92,((c+0.055)/1.055)**2.4)
g=np.exp(np.linspace(np.log(.004),np.log(4),64)); R,G,B=np.meshgrid(g,g,g,indexing="ij"); L=np.stack([R,G,B],-1).reshape(-1,3); P=s(film.develop(L)); Q=s(m.develop(L))
for name,c in dict(asphalt_shade=(39,46,58),pavement=(18,21,27),lawn_shade=(35,44,34),wall_shade=(99,116,135),sky=(84,140,202),highsky=(40,85,150),dusk=(30,42,70),dusk2=(48,60,95),night=(12,15,24),water=(40,60,70),far=(90,105,130),leaf=(40,60,20)).items():
    k=np.argsort(((P-np.array(c))**2).sum(1))[:3]; print(f"{name:14}",P[k].mean(0).round(),"->",Q[k].mean(0).round())
mixed=lambda t: np.eye(3)*(1-t)+t*np.outer(np.ones(3),film.LUMINANCE)
def before(L):
    p=film._orange(L@mixed(.2).T,film.curve(L@mixed(.2).T))@np.linalg.inv(mixed(.1)).T; return p
for name,c in dict(asphalt_shade=(39,46,58),pavement=(18,21,27),highsky=(40,85,150),dusk=(30,42,70),dusk2=(48,60,95),night=(12,15,24)).items():
    k=np.argsort(((P-np.array(c))**2).sum(1))[:3]; p=before(L[k]).mean(0); print(name,p.round(4),"r/g",(p[0]/p[1]).round(2),"b/g",(p[2]/p[1]).round(2),"light",(L[k].mean(0)/L[k].mean(0)[1]).round(2))
