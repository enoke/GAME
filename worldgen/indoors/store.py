"""Build the inside of houses and save each in a file of its own, with a list of all of them for the game."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from ..region import files
from .check import Ground, flights
from .fabric import DEEP, Storey, Windows
from .furnish import furnish, style_of
from .house import House
from .plan import _seed, lay_out

LEAVES = ("plain", "steel", "wood", "glazed")
SOURCE = Path(__file__).parent


def _code() -> str:
    """Changes when the rules change by which insides are made."""
    text = b"".join(p.read_bytes() for p in sorted(SOURCE.glob("*.py")))
    return hashlib.sha1(text).hexdigest()[:12]


def _signature(house: House, level, windows: Windows) -> bytes:
    """Equal for storeys whose insides are the same."""
    rows = [str(round(level.high, 3))]
    for r in level.rooms:
        s = r.shaft
        ends = (level.index == s.low, level.index < s.high) if s is not None else ()
        rows.append(f"{r.kind}{r.tall}{ends}" + np.round(np.asarray(r.shape.exterior.coords), 2).tobytes().hex())
    for w in level.ways:
        rows.append(f"{np.round(w.place, 2).tolist()}{w.width:.2f}{w.high:.2f}{w.rooms}{w.style}")
    for a, u, side, depth in windows.rows:
        near = side[(side[:, 3] > level.z + 0.1) & (side[:, 2] < level.z + level.high * max([r.tall for r in level.rooms] or [1]))]
        rows.append(np.round(near - (0, 0, level.z, level.z), 2).tobytes().hex() + np.round(a, 2).tobytes().hex())
    return hashlib.sha1("|".join(rows).encode()).digest()


def _bodies(items: list[tuple]) -> dict[str, np.ndarray]:
    """Places of the pieces of one storey as the game wants them: three rows of a matrix, a colour and the distance to daylight."""
    rows: dict[str, list] = {}
    for kind, x, y, z, turn, sx, sy, sz, r, g, b, day in items:
        c, s = np.cos(turn), np.sin(turn)
        # x east, y north, z up become x, z up, -y; the pieces are saved in the same axes.
        rows.setdefault(kind, []).append((c * sx, 0, s * sy, x, 0, sz, 0, z, -s * sx, 0, c * sy, -y, r, g, b, min(day / DEEP, 1.0)))
    return {k: np.round(np.array(v, float) * 1024).astype("<f4") / np.float32(1024) for k, v in rows.items()}


def build(house: House, path: Path, made: str = "") -> dict:
    """Lay out one house and write its file. Returns what the list of houses says about it."""
    lay_out(house)
    windows, style = Windows(house), style_of(house, _seed(house.key, "style"))
    sections, plans, storeys, seen, lost = {}, [], [], {}, []
    z0 = house.levels[0].z
    ground = {}
    for level in house.levels:
        mark = _signature(house, level, windows)
        if mark not in seen:
            k = seen[mark] = len(plans)
            storey = Storey(house, level, windows, style)
            items = furnish(storey, _seed(house.key, mark.hex()), style)
            items += [("bay_lamp" if wide > 0.5 else "panel_lamp", x, y, z, turn, 1, 1, 1, 1, 1, 1, DEEP) for x, y, z, wide, _, turn in storey.lamps]
            storey.finish()
            for name, values in storey.sheet.arrays().items():
                sections[f"p{k}.{name}"] = values
            sections[f"p{k}.solid"] = (np.round(np.asarray(storey.sheet.solid).reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1) * 512) / 512).reshape(-1, 3, 3)[:, ::-1].astype("<f4")
            sections[f"p{k}.leaves"] = np.array([(x, y, a, w, side, LEAVES.index(kind)) for x, y, a, w, side, kind in storey.leaves], "<f4").reshape(-1, 6)
            sections[f"p{k}.lamps"] = np.array([(x, z, -y) for x, y, z, *_ in storey.lamps], "<f4").reshape(-1, 3)
            bodies = _bodies(items)
            for name, rows in bodies.items():
                sections[f"p{k}.f.{name}"] = rows
            plans.append({"pieces": sorted(bodies), "signs": [[round(float(v), 2) for v in (*s["at"], np.arctan2(s["face"][1], s["face"][0]))] for s in storey.signs]})
            storey.k = k
        else:
            k = seen[mark]
            storey = None
        signs = [[r.number, r.label] for r in _signed(level)]
        storeys.append({"z": round(level.z - z0, 3), "high": round(level.high, 3), "floor": level.floor, "plan": k, "signs": signs})
        if storey is None:
            storey = Storey.__new__(Storey)
            storey.__dict__ = {**ground[k].storey.__dict__, "level": level}
            g = Ground.__new__(Ground)
            g.__dict__ = {**ground[k].__dict__, "storey": storey}
        else:
            g = ground[k] = Ground(storey)
        level.ground = g
    tour, lost = _tour(house)
    outline = house.levels[0].shape
    rooms = sum(1 for lv in house.levels for r in lv.rooms if r.group in ("room", "hall"))
    doors = [{"place": [round(float(v), 3) for v in house.local(d.place)], "face": round(float(np.arctan2(*(house.axes @ (np.sin(np.radians(d.heading)), np.cos(np.radians(d.heading))))[::-1])), 4), "width": round(d.width, 2), "high": round(d.high, 2), "z": round(d.z - z0, 3)} for d in house.doors]
    box = [round(float(v), 2) for v in np.concatenate([np.min([lv.shape.bounds for lv in house.levels], 0)[:2], np.max([lv.shape.bounds for lv in house.levels], 0)[2:]])]
    about = {"kind": "indoors", "name": house.name, "made": made, "levels": storeys, "plans": plans, "tour": tour}
    files.write(path, sections, about)
    return {"key": house.key, "name": house.name, "use": house.kind, "z": round(z0, 3), "turn": round(house.turn, 5), "box": box, "high": round(house.levels[-1].z + house.levels[-1].high - z0, 2), "storeys": len(house.levels), "rooms": rooms,
            "area": round(sum(lv.shape.area for lv in house.levels)), "doors": doors, "lost": lost, "bytes": path.stat().st_size, "outline": [[round(float(v), 1) for v in p] for p in outline.simplify(0.3).exterior.coords]}


def _signed(level) -> list:
    """The rooms that have a sign, in the order in which fabric.py hangs them."""
    return [level.rooms[w.rooms[1]] for w in level.ways if w.style in ("leaf", "double") and w.rooms[1] >= 0 and level.rooms[w.rooms[1]].group in ("room", "hall", "toilet")]


def _tour(house: House) -> tuple[list, list]:
    """A walk for the test in the game: through the door, into a room, and up to a room on the highest storey. Also the rooms that nobody can reach."""
    levels = {lv.index: lv for lv in house.levels}
    z0 = house.levels[0].z
    lost, way = [], []
    entries = [e for e in house.spec["_entries"] if e[0] in levels]
    known: dict[int, list] = {}
    for index, place, door in entries:
        inward = house.axes @ -np.array([np.sin(np.radians(door.heading)), np.cos(np.radians(door.heading))])
        known.setdefault(index, []).append((np.asarray(place), inward))
    if not entries:
        return [], ["no entrance"]
    stairs = [s for s in house.shafts if s.kind == "stairs"]
    first = entries[0][0]
    place, inward = known[first][0]
    todo, starts = [first], {first: place + inward * (house.depth + 0.6)}
    order = []
    while todo:
        k = todo.pop(0)
        order.append(k)
        g = levels[k].ground
        if not g.walk(starts[k]):
            lost.append(f"{levels[k].floor}F: no start")
            continue
        for s in stairs:
            for other in (k + 1, k - 1):
                if s.low <= min(k, other) and max(k, other) <= s.high and other in levels and other not in starts:
                    o, u, v = g.storey._frame(s)
                    spot = o + u * s.landing / 2 + v * (s.width / 2 - 0.075)
                    if g.path(spot) is not None:
                        starts[other] = spot
                        todo.append(other)
        for i, room in enumerate(levels[k].rooms):
            if room.group != "lift" and not g.reaches(i):
                lost.append(f"{levels[k].floor}F {room.number} {room.kind}")
    lost += [f"{lv.floor}F: no way up" for lv in house.levels if lv.index not in starts]

    spot, z = place - inward * 2.2, levels[first].z - z0
    way = [[*spot, z]]
    def go(k: int, start, end):
        g = levels[k].ground
        if not g.walk(start):
            return start
        p = g.path(end)
        if p is None:
            return start
        way.extend([*q, levels[k].z - z0] for q in p)
        return p[-1]
    def visit(k: int, start):
        rooms = [r for i, r in enumerate(levels[k].rooms) if r.group in ("room", "hall") and levels[k].ground.reaches(i)]
        if not rooms:
            return start
        room = min(rooms, key=lambda r: abs(np.hypot(*(np.array(r.shape.centroid.coords[0]) - start)) - 14))
        w = next((w for w in levels[k].ways if room is levels[k].rooms[w.rooms[1]]), None)
        n = np.array(room.shape.representative_point().coords[0])
        end = n if w is None else w.place + np.sign((n - w.place) @ np.array([-w.along[1], w.along[0]])) * np.array([-w.along[1], w.along[0]]) * 0.9
        return go(k, start, end)
    levels[first].ground.walk(starts[first])
    here, k = visit(first, starts[first]), first
    while k < max(levels):
        up = [s for s in stairs if s.low <= k < s.high and all(j in levels for j in range(k, s.high + 1))]
        if not up:
            break
        s = max(up, key=lambda q: q.high)
        steps = flights(levels[k].ground.storey, s)
        here = go(k, here, np.array(steps[0][:2]))
        while k < s.high:
            way.extend([x, y, levels[k].z - z0 + h] for x, y, h in flights(levels[k].ground.storey, s))
            k += 1
        here = np.array(steps[-1][:2])
    if k != first:
        levels[k].ground.walk(here)
        visit(k, here)
    return [[round(float(v), 2) for v in p] for p in way], lost


def _work(job: tuple) -> dict:
    house, path, made = pickle.loads(job[0]), Path(job[1]), job[2]
    try:
        return build(house, path, made)
    except Exception as error:
        return {"key": house.key, "name": house.name, "failed": f"{type(error).__name__}: {error}"}


def write(folder: Path, m, log=print, workers: int = 6) -> list[dict]:
    """The insides of all houses of a landmark model, and index.json. Houses that did not change are kept."""
    folder.mkdir(parents=True, exist_ok=True)
    code, old, jobs = _code(), {}, []
    if (folder / "index.json").exists():
        old = {e["key"]: e for e in json.loads((folder / "index.json").read_text("utf-8"))}
    entries = {}
    for house in m.houses:
        blob = pickle.dumps(house)
        made = f"{code}-{zlib.crc32(blob):08x}"
        path = folder / f"{house.key}.land"
        if old.get(house.key, {}).get("made") == made and path.exists():
            entries[house.key] = old[house.key]
        else:
            jobs.append((blob, str(path), made))
    if jobs:
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
        with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
            for job, entry in zip(jobs, pool.map(_work, jobs, chunksize=1)):
                if "failed" in entry:
                    log(f"      inside of {entry['name']} failed: {entry['failed']}")
                    continue
                entries[entry["key"]] = entry | {"made": job[2]}
    result = []
    for house in m.houses:
        entry = entries.get(house.key)
        if entry is None:
            continue
        at, ahead = m.scene(house.origin), m.scene(house.origin + house.axes[0] * 100)
        d = ahead - at
        entry = entry | {"at": [round(float(v), 3) for v in at], "turn": round(float(np.arctan2(d[1], d[0])), 5)}
        result.append(entry)
    keep = {f"{e['key']}.land" for e in result}
    for path in folder.glob("*.land"):
        if path.name not in keep:
            path.unlink()
    (folder / "index.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), "utf-8")
    log(f"      insides of {len(result)} houses, {sum(e['storeys'] for e in result)} storeys, {sum(e['rooms'] for e in result)} rooms, {sum(e['bytes'] for e in result) / 1e6:.1f} MB")
    return result
