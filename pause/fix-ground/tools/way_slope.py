"""way_slope.py DIR NAME...: heights from the main door straight out, and the steepest metre on the way from the door to the first road, along the laid ways."""
import json,sys,numpy as np,shapely
from pathlib import Path
from scipy.ndimage import map_coordinates
from shapely.geometry import LineString,Point,Polygon
S=Path(__file__).parent; sys.path.insert(0,str(S/'r2'))
from worldgen.compose.roads import is_road
from worldgen.compose.ground import road_width
D=Path(sys.argv[1]); F=json.load(open(D/'features.json',encoding='utf-8')); h=np.fromfile(D/'near.r32','<f4').reshape(2048,2048)
at=lambda p: map_coordinates(h,[np.atleast_1d(-np.asarray(p,float)[...,1]/2+1023.5),np.atleast_1d(np.asarray(p,float)[...,0]/2+1023.5)],order=1)[...]
def report(n):
    own=[f for f in F if f['tags'].get('worldgen:court')==n]
    sight=[f for f in own if f['type']=='sight']
    if not sight: print(n,'no sight'); return
    p=np.array(sight[0]['points'])[:4,:2]; a,b=(p[0]+p[1])/2,(p[2]+p[3])/2; u=(b-a)/np.hypot(*(b-a))
    roads=[(LineString(np.asarray(f['points'],float)[:,:2]),road_width(f)/2) for f in F if f['kind']=='highway' and f['shape']=='line' and is_road(f)]
    print(n,'door',a.round(1),'out',u.round(2)); print('  straight ahead:',' '.join('%d:%+.1f'%(s,(at(a+u*s)-at(a+u*.5))[0]) for s in range(1,31,2)))
    for f in own:
        if f['kind']=='highway': q=np.asarray(f['points'],float)[:,:2]; print('  ',f['type'],f['shape'],f['tags'].get('width',''),'%.1f m'%(LineString(q).length) if f['shape']=='line' else '%.0f m2'%Polygon(q).area, 'z %.1f -> %.1f'%(at(q[0])[0],at(q[-1])[0]), 'distance from door %.1f .. %.1f'%(((q-a)@u).min(),((q-a)@u).max()))
    near=min(roads,key=lambda r:r[0].distance(Point(a))-r[1]); print('   nearest road edge %.1f m away, at height %+.1f'%(near[0].distance(Point(a))-near[1],(at(np.array(near[0].interpolate(near[0].project(Point(a))).coords[0]))-at(a+u))[0]))
for n in sys.argv[2:]: report(n)
