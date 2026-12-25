"""houses.py : note what the shells of 清大 tell the insides, for quick tries. houses.py NAME... : build the insides of these houses into the scene _rooms."""
import json, pickle, sys, time
from pathlib import Path
import numpy as np
ROOT = Path("C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/photo/vista/next"); sys.path.insert(0, str(ROOT))
HERE = Path(__file__).parent
SCENE, MINE = ROOT / "data/scenes/清華大學與交通大學", ROOT / "data/scenes/_rooms"

class Stub:
    def __init__(self, houses, a, b):
        self.houses, self.a, self.b = houses, a, b
    def scene(self, p):
        return np.asarray(p, float) @ self.a + self.b

if __name__ == "__main__":
    t = time.time()
    from worldgen.indoors import store
    if len(sys.argv) == 1:
        from worldgen.compose import terrain
        from worldgen.geo import Grid, LocalFrame
        from worldgen.landmarks import nthu
        from worldgen.landmarks.nthu import kit as K
        scene = json.loads((SCENE / "scene.json").read_text("utf-8"))
        features = json.loads((SCENE / "features.json").read_text("utf-8"))
        frame, grid = LocalFrame(scene["lat"], scene["lon"]), Grid(scene["near"]["size"], scene["near"]["spacing"])
        near = np.fromfile(SCENE / "near.r32", "<f4").reshape(grid.size, grid.size)
        ground = lambda x, y: terrain.sample(near, grid, x, y)
        nthu.amend(features)
        m = K.Campus(frame, ground)
        nthu._houses(m, features)
        o = np.asarray(m.scene(np.zeros(2)), float)
        a = np.array([np.asarray(m.scene(np.array(v, float))) - o for v in ((1, 0), (0, 1))])
        pickle.dump((m.houses, a, o), open(HERE / "houses.pkl", "wb"))
        print(len(m.houses), "houses", a.tolist(), o, f"{time.time() - t:.0f} s")
    else:
        houses, a, o = pickle.load(open(HERE / "houses.pkl", "rb"))
        from worldgen.landmarks.nthu import rooms
        chosen = [h for h in houses if any(n == h.name or n == h.key for n in sys.argv[1:])]
        for h in chosen:
            for name, use in rooms.USES.items():  # the wishes may have changed since
                if rooms.LABELS.get(name, name) == h.name and not isinstance(use, str):
                    h.kind = use[0]; h.spec = {**h.spec, **use[1]} if h.spec else dict(use[1])
        for e in store.write(MINE / "indoors/nthu", Stub(chosen, a, o), workers=1):
            print(e["key"], e["name"], e["storeys"], "storeys", e["rooms"], "rooms", e["bytes"] // 1000, "kB", "lost", len(e["lost"]))
        print(f"{time.time() - t:.0f} s")
