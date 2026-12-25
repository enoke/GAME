from pathlib import Path
import numpy as np, json,sys
from collections import Counter
v=Path(__file__).parent
sys.path.insert(0,str(v/'next'))
from worldgen.region import files
root=v/'next/data/scenes/_rooms/indoors'
lib=files.read(v/'next/godot/assets/indoors/pieces.land')[0]['pieces']
for mode in sys.argv[1:]:
    d=root/mode if mode in ('nthu','nycu') else v.parent.parent/'indoors/r2hao' if mode=='r2hao' else v/mode
    h=json.loads((d/'index.json').read_text('utf8'))
    tally=Counter()
    doors=set()
    seen=set()
    for e in h:
        about, data=files.read(d/(e['key']+'.land'))
        assert about['levels']
        for j,plan in enumerate(about['plans']):
            c=plan['pieces']
            assert c.keys()<=lib.keys(),set(c)-lib.keys()
            tally.update(c)
            entries=np.frombuffer(data[f'p{j}.pieces'],'<i4').reshape(8,-1).cumsum(axis=1).T
            assert sum(c.values())==len(entries)
            assert (entries[:,4:7]>0).all()
            hinges=np.frombuffer(data[f'p{j}.leaves'],'<f4').reshape(-1,6)
            doors.update(hinges[:,5].astype(int).tolist())
            assert np.isfinite(hinges).all()
            if c.get('ring_ceiling'):
                assert c.get('granite_post')==4 and c.get('curved_desk')==3 and c.get('recessed_lamp')==28, c
                data_by_kind={}
                offset=0
                for kind,n in c.items():
                    data_by_kind[kind]=entries[offset:offset+n]
                    offset+=n
                for kind in ['granite_post','curved_desk','stone_curb','red_form','felt_screen']:
                    if kind in data_by_kind: assert (data_by_kind[kind][:,1]==0).all()
                ring=data_by_kind['ring_ceiling'][0]
                table=data_by_kind['curved_desk'].mean(axis=0)
                front=table[[0,2]]-ring[[0,2]]
                front=front/np.linalg.norm(front)
                spots=[]
                for label,dist,side,pitch in [('entry',6.8,0,2),('entry2',7.1,3.6,-9),('frontdesk',3.86,-1.51,-11),('granite',5.9,-2,-24)]:
                    q=ring[[0,2]]/512+dist*front+side*np.array([-front[1],front[0]])
                    a=np.degrees(np.arctan2(q[1]-ring[2]/512,ring[0]/512-q[0]))
                    spots.append(f"{label},{e['key']},{2 if mode=='r2hao' else 1},{q[0]:.2f},{-q[1]:.2f},1.5,{a:.1f},{pitch}")
                (v/('cv_r2.txt' if mode=='r2hao' else 'cv_service.txt')).write_text(';'.join(spots),'utf8')
            seen.add(e['key'])
    print(mode,len(seen),'houses, rooms',sum(e['rooms'] for e in h),'lost',sum(len(e['lost']) for e in h),'door types',sorted(doors), {k:tally[k] for k in ('granite_post','recessed_lamp','ring_ceiling','meter','shell_chair','booth_wall','trophy_case','planter','belt_posts') if tally[k]})
    if mode=='nycu': assert tally['ring_ceiling']==1
    if mode=='nthu':
        assert len(seen)==22
        assert tally['meter']>0 and tally['shell_chair']>0
        assert set(range(5,9))<=doors

