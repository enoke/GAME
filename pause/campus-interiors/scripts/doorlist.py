"""doorlist.py: one table of the front doors: what the flood says, what the game's walk from the road said."""
import json,os,re
R={k:json.load(open(f'reach{k}.json',encoding='utf8')) for k in('2','_f')}; walk={}
for n in ['n0','n1']+[f'c{i}' for i in range(8)]+['g1']:
    t=open(f'r2w_{n}.txt',encoding='utf8').read(); d=json.load(open(f'w_{n}.json',encoding='utf8')); assert 'walked' in t,n
    bad=set(re.findall(r'^  (.+?): stuck',t,re.M))
    for k,v in d.items(): walk.setdefault(k,[]).append((n,v['name'] in bad,v.get('from') is not None,v['name']))
why={'8d32':'flight runs against the neighbour, walls on both sides','581b':'flight runs against the neighbour','7fc7':'flight runs against the neighbour','a17a':'flight lies between the walls of another flight','8f71':'door opens into the closed yard of 學生九舍 and 十舍','4bfa':'closed yard','7c30':'closed yard','8ac7':'closed yard of 科學三館','6d11':'14 m2 between two walls of 電子資訊大樓','816d':'edge of 14 to 25 cm at the foot of the stairs','a6ba':'edge of 14 to 25 cm at the foot of the stairs','8ee7':'edge of 14 to 25 cm at the foot of the stairs','f34f':'edge of 14 to 25 cm at the foot of the stairs','bdc9':'the flight of da63 ends 0.9 m before its door','da63':'its flight ends at the wall of bdc9'}
rows=[]; n=dict(ok=0)
for k,v in R['2'].items():
    c=any(d['way'] for d in v['doors']); f=R['_f'].get(k); f=None if f is None else any(d['way'] for d in f['doors']); w=walk.get(k,[]); good=[x for x in w if x[2] and not x[1]]
    s=k[:4]
    if c and f is not False: n['ok']+=1; continue
    rows.append((v['name'],s,v['campus'],'open' if c else 'shut',{None:'-',True:'open',False:'shut'}[f],'walked in and out from the road ('+good[0][0]+')' if good else 'stopped or name shared with a house that stopped' if w else 'not walked from the road yet',why.get(s,'not looked at closer yet')))
print('house | key | campus | flood 0.25 m, banks barred (16:00) | flood 0.125 m, banks not barred (15:28) | walk in the game | reason'); print('\n'.join(' | '.join(r) for r in rows)); print(n['ok'],'other houses: open')
