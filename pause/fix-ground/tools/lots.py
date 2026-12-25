"""lots.py [DIR]: how far parking lots and courts are from a plane, inside the campuses."""
import json,sys,numpy as np,shapely
from shapely.geometry import Polygon
from scipy.ndimage import map_coordinates
D=sys.argv[1] if len(sys.argv)>1 else 'C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground/pit'
F=json.load(open(D+'/features.json',encoding='utf-8')); h=np.fromfile(D+'/near.r32','<f4').reshape(2048,2048)
at=lambda x,y: map_coordinates(h,[-y/2+1023.5,x/2+1023.5],order=1); rows=[]
for f in F:
    if f['shape']=='area' and f['type'] in ('parking','pitch','motorcycle_parking','bicycle_parking') and len(f['points'])>3:
        q=Polygon([p[:2] for p in f['points']]).buffer(0); c=q.centroid
        if abs(c.x)>1000 or abs(c.y)>1000 or q.area<30: continue
        x0,y0,x1,y1=q.bounds; X,Y=(v.ravel() for v in np.meshgrid(np.arange(x0,x1,1.),np.arange(y0,y1,1.))); i=shapely.contains_xy(q,X,Y); X,Y=X[i],Y[i]
        if len(X)<8: continue
        z=at(X,Y); A=np.c_[np.ones(len(X)),X-c.x,Y-c.y]; s=np.linalg.lstsq(A,z,rcond=None)[0]; r=z-A@s; g=np.hypot((at(X+1,Y)-at(X-1,Y))/2,(at(X,Y+1)-at(X,Y-1))/2)
        rows.append((np.abs(r).max(),np.percentile(g,95),np.hypot(*s[1:]),q.area,f['type'],f['tags'].get('name',''),round(c.x),round(c.y)))
rows.sort(reverse=True); print(len(rows),'off plane >0.3: %d >0.6: %d; p95 slope >12%%: %d >25%%: %d'%(sum(r[0]>.3 for r in rows),sum(r[0]>.6 for r in rows),sum(r[1]>.12 for r in rows),sum(r[1]>.25 for r in rows)))
for r in rows[:26]: print('off %.2f  slope95 %.0f%%  plane %.0f%%  %d m2 %s %s (%d, %d)'%(r[0],r[1]*100,r[2]*100,*r[3:]))
