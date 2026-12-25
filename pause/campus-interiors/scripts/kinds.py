import sys,pickle,warnings,collections; warnings.simplefilter('ignore')
sys.path.insert(0,'C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/indoors/dev10')
from worldgen.indoors.plan import lay_out
for c in ('nthu','nycu'):
    for h in pickle.load(open(f'fin_{c}.pkl','rb')):
        if any(n in h.name for n in sys.argv[1:]):
            if not h.levels: lay_out(h)
            for l in h.levels: print(h.name,l.floor,dict(collections.Counter(r.kind for r in l.rooms)))
