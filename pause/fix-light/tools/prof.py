import re,sys
t=open(sys.argv[1],encoding='utf8',errors='replace').read()
last=None
for l in t.splitlines():
    if 'GPU PROFILE' in l: last={}
    m=re.match(r'\s*-(.+?): ([\d.]+)ms',l)
    if m and last is not None: last[m[1]]=float(m[2])
    if ' alt ' in l: print(l, last and {k[7:20]:round(v,1) for k,v in last.items() if v>.5 and 'Canvas' not in k})
    if 'rror' in l.lower() or 'waited' in l: print(l[:200])
