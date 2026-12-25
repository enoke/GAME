"""strict.py CODE PRE BODY keys/names...: rooms lost if the player were as wide as in the game to the centimetre."""
import sys, pickle; sys.path.insert(0, sys.argv[1])
from pathlib import Path
from worldgen.indoors import store, check
check.BODY = float(sys.argv[3]); want = sys.argv[4:]
for c in ('nthu', 'nycu'):
    for h in pickle.load(open(f'{sys.argv[2]}_{c}.pkl', 'rb')):
        if not any(w == h.name or h.key.startswith(w) for w in want): continue
        e = store.build(h, Path('t_strict.land')); print(h.name, h.key[:4], e['rooms'], 'lost', len(e['lost']), e['lost'][:8], flush=True)
Path('t_strict.land').unlink(missing_ok=True)
