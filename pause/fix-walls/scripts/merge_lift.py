import re
from pathlib import Path
W=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3/worldgen/landmarks"); G=Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/ground/r2/worldgen/landmarks")
read=lambda p: p.read_text("utf-8").replace("\r\n","\n")
def once(t,a,b):
    assert t.count(a)==1,(t.count(a),a[:80]); return t.replace(a,b)
k,g=read(W/"nthu/kit.py"),read(G/"nthu/kit.py")
assert "def lift" not in k
line=next(l for l in g.split("\n") if l.startswith("LIFTED"))
door=next(l for l in k.split("\n") if l.startswith("DOOR = "))
k=once(k,door,door+"\n"+line)
lift=g[g.index("def lift("):g.index("def rooms(m: Campus")]
k=once(k,"def rooms(m: Campus",lift+"def rooms(m: Campus")
(W/"nthu/kit.py").write_text(k,"utf-8",newline="\n")
for c,names in (("nthu",'{"劉炯朗館"}'),("nycu","LEVELS")):
    t=read(W/c/"__init__.py")
    t=once(t,"    cuts = K.cuts(plain, features)\n",f"    cuts = K.cuts(plain, features)\n    if K.lift(plain, features, {names}):\n        plain = K.Campus(frame, ground, far=True)\n        _houses(plain, features)\n        cuts = K.cuts(plain, features)\n")
    t=once(t,"courts.beside(features, cuts) + exact",f'courts.beside(features, cuts) + courts.ramps(features, "{c}") + exact')
    (W/c/"__init__.py").write_text(t,"utf-8",newline="\n")
