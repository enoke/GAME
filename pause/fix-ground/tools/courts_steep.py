"""courts_steep.py [SCENEDIR]: how steep the squares before the doors are, and how far the ground rises or falls before every main door."""
import json, sys, numpy as np, shapely
from shapely.geometry import Polygon
from scipy.ndimage import map_coordinates
D=sys.argv[1] if len(sys.argv)>1 else 'C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground/out3/清華大學與交通大學'
F=json.load(open(D+'/features.json',encoding='utf-8')); h=np.fromfile(D+'/near.r32','<f4').reshape(2048,2048)
at=lambda p: map_coordinates(h,[-np.asarray(p)[...,1]/2+1023.5,np.asarray(p)[...,0]/2+1023.5],order=1)
doors={}; rows=[]
for f in F:
    n=f['tags'].get('worldgen:court')
    if n and f['type']=='sight':
        p=np.array(f['points'])[:4,:2]; a,b=(p[0]+p[1])/2,(p[2]+p[3])/2; u=(b-a)/np.hypot(*(b-a)); L=np.hypot(*(b-a)); s=np.arange(0,min(L,20)+.1,1.); z=at(a+u*s[:,None]); doors.setdefault(n,[]).append((a,u,s,z))
for f in F:
    n=f['tags'].get('worldgen:court')
    if n and f['type']=='pedestrian':
        q=Polygon(np.array(f['points'])[:,:2]).buffer(0); x0,y0,x1,y1=q.bounds; X,Y=np.meshgrid(np.arange(x0,x1,.5),np.arange(y0,y1,.5)); i=shapely.contains_xy(q,X,Y)
        P=np.stack([X,Y],-1); g=np.hypot((at(P+[1,0])-at(P-[1,0]))/2,(at(P+[0,1])-at(P-[0,1]))/2)[i]
        if len(g): rows.append((np.percentile(g,90),np.percentile(g,50),q.area,n,at(P)[i].min(),at(P)[i].max()))
rows.sort(reverse=True); print('squares',len(rows),'p90 slope >12 %%: %d, >25 %%: %d, >50 %%: %d'%tuple(sum(r[0]>v for r in rows) for v in (.12,.25,.5)))
for r in rows[:45]:
    d=doors.get(r[3]); z=d[0][3] if d else np.zeros(9); print('%.0f%% %.0f%% %4.0fm2 %s fall %.1f | ahead 3 m %+.1f 6 m %+.1f 9 m %+.1f 14 m %+.1f | door %.0f %.0f'%(r[0]*100,r[1]*100,r[2],r[3],r[5]-r[4],*[z[min(k,len(z)-1)]-z[0] for k in (3,6,9,14)],*(d[0][0] if d else (0,0))))
