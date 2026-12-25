"""view.py OUT nthu|nycu NAME[:TURN[:FAR]]...: build single houses into glb/ with a patch of ground, for view.gd. Pictures: from the door at eye height, and from a corner above."""
import sys, json, time; sys.path.insert(0, "C:/Users/enoke/AppData/Local/Temp/claude/s/579422097956/scratchpad/walls/r3"); sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from pathlib import Path
from worldgen.geo import LocalFrame, Grid
from worldgen.compose import terrain
from worldgen.landmarks import nthu, nycu
from worldgen.landmarks.nthu import kit as K, north, south, buildings, rooms, roofs
from worldgen.landmarks.nycu import rooms as nr
S = Path("data/scenes/清華大學與交通大學"); sc = json.loads((S/"scene.json").read_text("utf-8"))
fr, g = LocalFrame(sc["lat"], sc["lon"]), Grid(sc["near"]["size"], sc["near"]["spacing"])
near = np.fromfile(S/"near.r32", "<f4").reshape(g.size, g.size); at = lambda x, y: terrain.sample(near, g, x, y)
f = json.loads((S/"features.json").read_text("utf-8")); out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
mod = {"nthu": nthu, "nycu": nycu}[sys.argv[2]]; mod.amend(f); f[:] = [q for q in f if not (q["kind"] == "worldgen" and q["type"] in ("base", "door"))]; jobs = []
if mod is nycu:
    plain = K.Campus(fr, at); plain.learn_ways(f); spots = []
    for q in [q for q in f if q['kind'] == 'building' and mod.replaces(q) and q['tags'].get('name') in nycu.LEVELS]: spots += nycu.LEVELS[q['tags']['name']](plain, nycu.whole(plain.shape(q))[0])
    near = terrain.level_sites(near, g, [{**p, "ring": plain.scene(p["ring"]).tolist()} for p in spots])
def raise_house(m, want):
    if want.startswith("文學館"):
        with m.house("王默人周安儀文學館", south.LITERATURE, "arts", floors=south.LITERATURE_FLOORS): south.literature(m)
        return "王默人周安儀文學館", south.LITERATURE
    q = next(q for q in f if q["kind"] == "building" and mod.replaces(q) and q["tags"].get("name", "").startswith(want) and q["shape"] == "area")
    n = q["tags"]["name"]; shape = m.shape(q); label, kind, own = rooms.use(n, q["tags"]); sp = {**north.LOOKS, **south.LOOKS}.get(n)
    with m.house(label, shape, kind, **own): sp(m, shape) if sp else buildings.raise_block(m, shape, buildings.TABLE[n], n)
    return n, shape
if mod is nthu:
    plain = K.Campus(fr, at, far=True); plain.learn_ways(f)
    for v in sys.argv[3:]:
        if v not in ("校門", "蒙民偉廣場", "人社一館廣場"): raise_house(plain, v.split(":")[0])
    near = terrain.level_sites(near, g, K.cuts(plain, f) + north.sites(plain) + south.sites(plain))
for ask in sys.argv[3:]:
    if ask in ("校門", "蒙民偉廣場", "人社一館廣場"):
        m = K.Campus(fr, at); m.learn_ways(f)
        if ask == "校門": from worldgen.landmarks.nthu import gate; gate.main_gate(m, f); c = np.array([236.0, 660.0])
        i = len(jobs); m.write(out/f"{i}.glb", ground=at, fine=0.8); s0 = m.scene(c); N = 121; xs = s0[0] + (np.arange(N) - 60) * 2.0; ys = s0[1] + (np.arange(N) - 60) * 2.0
        np.asarray(at(*np.meshgrid(xs, ys)), "<f4").tofile(out/f"{i}.r32"); e = c + np.array([18.0, 16.0]); z = float(m.at(*c))
        jobs.append(dict(name=ask, file=f"{i}.glb", ground=f"{i}.r32", x=float(xs[0]), y=float(ys[0]), views=[["a", float(e[0]), z + 1.8, float(-e[1]), float(c[0]), z + 3.0, float(-c[1]), 58]])); print(ask, m.triangles); continue
    want, *more = ask.split(":"); turn = float(more[0] or 0) if more else 0.0; far = float(more[1]) if len(more) > 1 else 0.0
    m = K.Campus(fr, at); m.learn_ways(f)
    if mod is nthu: n, shape = raise_house(m, want)
    else:
        q = next(q for q in f if q["kind"] == "building" and mod.replaces(q) and q["tags"].get("name", "").startswith(want) and q["shape"] == "area")
        n = q["tags"]["name"]; shape = nycu.whole(m.shape(q))[0]; label, kind, own = nr.use(n)
        with m.house(label, shape, kind, **own): nycu.MODELS[n](m, shape, m.at)
    roofs.furnish(m); i = len(jobs)
    from worldgen.landmarks.nthu import slopes; print('beams along', slopes.lay(m, f), 'm')
    if "大門" in n and mod is nycu:
        around = K.Mesh(); nycu._gate_walls(around, f, at)
        for key, parts in around.groups.items(): m.groups.setdefault(key, []).extend(parts)
    m.write(out/f"{i}.glb", ground=at, fine=0.8)
    c = np.array(shape.centroid.coords[0]); r = float(np.hypot(*(np.asarray(shape.exterior.coords)[:, :2] - c).T).max())
    d = m.houses[0].doors[0] if m.houses and m.houses[0].doors else None
    if d is not None: p, h = np.asarray(d.place), d.heading
    else: p, h = c, 180.0
    lo, hi = m.bounds(); top = float(hi[2])
    views = []
    way = K.outward(h + turn); side = K.rightward(h)
    away = far or float(np.clip(1.15 * r, 18, 60))
    for name, eye, aim in (("a", p + way * away + side * away * 0.35, p), ("b", p + K.outward(h) * 11 + side * 2.5, p), ("c", c + K.outward(h + 40 + turn) * r * 2.0, c)):
        z = float(m.at(*eye)) + (1.7 if name != "c" else 0.0)
        if name == "c": z = max(z, top) + r * 0.35
        base = float(d.z) if d is not None else float(m.at(*c))
        za = {"a": base + min(0.42 * (top - base), 9.0), "b": base + 2.2, "c": (top + base) / 2}[name]
        e, t = m.scene(eye), m.scene(aim); views.append([name, float(e[0]), z, float(-e[1]), float(t[0]), za, float(-t[1]), 58 if name != "c" else 45])
    s0 = m.scene(c); ix, iy = np.round((s0 + g.half) / g.spacing).astype(int) if hasattr(g, "half") else (0, 0)
    N = 121; xs = s0[0] + (np.arange(N) - 60) * 2.0; ys = s0[1] + (np.arange(N) - 60) * 2.0
    z = at(*np.meshgrid(xs, ys)); 
    for ring in K.cuts(m, []):
        from shapely.geometry import Polygon; import shapely
        X, Y = np.meshgrid(xs, ys); inside = shapely.contains_xy(Polygon(ring["ring"]), X, Y); z = np.where(inside, np.minimum(z, ring["height"]), z)
    np.asarray(z, "<f4").tofile(out/f"{i}.r32")
    jobs.append(dict(name=n, file=f"{i}.glb", ground=f"{i}.r32", x=float(xs[0]), y=float(ys[0]), views=views)); print(n, m.triangles)
(out/"jobs.json").write_text(json.dumps(jobs, ensure_ascii=False), "utf-8")
