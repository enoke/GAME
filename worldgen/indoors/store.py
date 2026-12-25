"""Build the inside of houses and save each in a file of its own, with a list of all of them for the game."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import zlib
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from shapely import union_all
from shapely.geometry import Point

from ..region import files
from .check import Ground, flights
from .fabric import Storey, Windows, flat
from .furnish import furnish, style_of
from .house import House, whole
from .light import chart
from .pieces import PIECES
from .plan import _seed, lay_out, storeys
from .programme import ROOMS

OWN = {"dorm", "graduate", "office", "club", "lab", "circuits", "code_lab", "wetlab", "studio", "meeting", "lounge", "classroom", "seminar"}  # people make themselves at home there, so equal storeys are furnished in three ways
LEAVES = ("plain", "steel", "wood", "glazed", "lift", "cream", "louvre", "blue", "cherry")
SOURCE = Path(__file__).parent


def _code() -> str:
    """Changes when the rules change by which insides are made."""
    text = b"".join(p.read_bytes() for p in sorted(SOURCE.glob("*.py")))
    return hashlib.sha1(text).hexdigest()[:12]


def _signature(house: House, level, windows: Windows) -> bytes:
    """Equal for storeys whose insides are the same."""
    spec = house.spec
    rows = [str(round(level.high, 3)), repr([zone for zone in spec["_zones"] if zone["level"] == level.index]), repr(spec["_looks"].get(level.index)), repr(spec.get("skylights")) if level is house.levels[-1] else "", str(level.index % 3 if any(r.kind in OWN for r in level.rooms) else 0)]
    for r in level.rooms:
        s = r.shaft
        ends = (level.index == s.low, level.index < s.high) if s is not None else ()
        rows.append(f"{r.kind}{r.theme}{r.tall}{ends}{[(np.round(q[0], 2).tolist(), *np.round(q[2:5], 2).tolist()) for q in r.holes]}" + np.round(np.asarray(r.shape.exterior.coords), 2).tobytes().hex())
    for w in level.ways:
        rows.append(f"{np.round(w.place, 2).tolist()}{w.width:.2f}{w.high:.2f}{w.rooms}{w.style}")
    for a, u, side, depth in windows.rows:
        near = side[(side[:, 3] > level.z + 0.1) & (side[:, 2] < level.z + level.high * max([r.tall for r in level.rooms] or [1]))]
        rows.append(np.round(near - (0, 0, level.z, level.z), 2).tobytes().hex() + np.round(a, 2).tobytes().hex())
    return hashlib.sha1("|".join(rows).encode()).digest()


GRAIN = 512  # steps in a metre


def _steps(rows: np.ndarray) -> np.ndarray:
    """The differences from row to row, one column after the other: small numbers that come again and again pack well."""
    return np.diff(rows.astype(np.int64), axis=0, prepend=np.zeros((1, rows.shape[1]), np.int64)).T.astype("<i4")


def _by_use(index: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The points in the order in which the triangles use them, and for every corner how far back its point lies: 0 is the next new one."""
    used, first, which = np.unique(index, return_index=True, return_inverse=True)
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    corner = rank[which.reshape(-1)]
    new = np.r_[0, np.maximum.accumulate(corner)[:-1] + 1]
    return used[order], (new - corner).astype("<i4")


def _sheet(arrays: dict) -> dict:
    """The faces of a storey: places as steps, colours and normals as the game takes them."""
    order, index = _by_use(arrays["index"])
    return {"vertex": _steps(np.round(arrays["vertex"][order] * GRAIN)), "colour": arrays["colour"][order], "normal": arrays["normal"][order], "index": index}


def _solid(faces: np.ndarray) -> dict:
    """What stops the player: triangles in the axes of the game."""
    places, index = np.unique(np.round(faces.reshape(-1, 3)[:, [0, 2, 1]] * (1, 1, -1) * GRAIN).astype(int), axis=0, return_inverse=True)
    order, index = _by_use(index.reshape(-1, 3)[:, ::-1].reshape(-1))
    return {"stops": _steps(places[order]), "faces": index}


def _pieces(items: list[tuple]) -> tuple[dict[str, int], np.ndarray]:
    """How many pieces of every kind a storey has, and their places: x, height, z, turn, three scales and the root of the colour."""
    items = sorted(items, key=lambda q: q[0])
    counts: dict[str, int] = {}
    for q in items:
        counts[q[0]] = counts.get(q[0], 0) + 1
    v = np.array([q[1:] for q in items], float).reshape(-1, 10)
    colour = np.round(np.sqrt(np.clip(v[:, 7:], 0, 1)) * 255) @ (65536, 256, 1)
    # x east, y north, z up become x, z up, -y; the pieces are saved in the same axes.
    return counts, _steps(np.round(np.c_[v[:, 0] * GRAIN, v[:, 2] * GRAIN, -v[:, 1] * GRAIN, v[:, 3] % (2 * np.pi) * 10000, v[:, 4:7] * 1000, colour]))


def build(house: House, path: Path, made: str = "") -> dict:
    """Lay out one house and write its file. Returns what the list of houses says about it."""
    lay_out(house)
    result = _raise(house, path, made)
    closets = {(lv.index, i) for lv, i in house.spec["_closed"]}
    if closets:  # a corner that nobody can get into is walled up
        for level in house.levels:
            keep = [i for i in range(len(level.rooms)) if (level.index, i) not in closets]
            order = {old: new for new, old in enumerate(keep)} | {-1: -1}
            level.rooms = [level.rooms[i] for i in keep]
            level.ways = [replace(w, rooms=(order[w.rooms[0]], order[w.rooms[1]])) for w in level.ways if w.rooms[0] in order and w.rooms[1] in order]
        result = _raise(house, path, made)
    return result


def _raise(house: House, path: Path, made: str) -> dict:
    windows, style = Windows(house), {**style_of(house, _seed(house.key, "style")), **house.spec.get("style", {})}
    sections, plans, storeys, seen, lost = {}, [], [], {}, []
    z0 = house.levels[0].z
    ground = {}
    for level in house.levels:
        mark = _signature(house, level, windows)
        if mark not in seen:
            k = seen[mark] = len(plans)
            storey = Storey(house, level, windows, style)
            items = furnish(storey, _seed(house.key, mark.hex()), style)
            items += [(lamp, x, y, z, turn, 1, 1, 1, 1, 1, 1) for x, y, z, lamp, turn in storey.lamps]
            for part in _lid(house, level):
                flat(storey.sheet, part, level.high - 0.03, (0.3, 0.3, 0.3), "paint", True)
            storey.finish()
            for name, values in (_sheet(storey.sheet.arrays()) | _solid(np.asarray(storey.sheet.solid))).items():
                sections[f"p{k}.{name}"] = values
            sections[f"p{k}.leaves"] = np.array([(x, y, a, w, side, LEAVES.index(kind)) for x, y, a, w, side, kind in storey.leaves], "<f4").reshape(-1, 6)
            sections[f"p{k}.glass"] = np.array([(x0, z0, -y0, x1, z1, -y1) for x0, y0, z0, x1, y1, z1 in storey.clear], "<f4").reshape(-1, 6)
            sections[f"p{k}.lamps"] = np.array([(x, z, -y) for x, y, z, *_ in storey.lamps], "<f4").reshape(-1, 3)
            counts, sections[f"p{k}.pieces"] = _pieces(items)
            sections[f"p{k}.light"], where = chart(storey, items, PIECES)
            plans.append({"pieces": counts, "light": where, "signs": [[round(float(v), 2) for v in (*s["at"], np.arctan2(s["face"][1], s["face"][0]))] for s in storey.signs]})
            storey.k = k
        else:
            k = seen[mark]
            storey = None
        signs = [[r.number, r.label] for r in _signed(level)]
        storeys.append({"z": round(level.z - z0, 3), "high": round(level.high, 3), "floor": level.floor, "plan": k, "signs": signs, **({"roof": True} if level.roof else {})})
        if storey is None:
            storey = Storey.__new__(Storey)
            storey.__dict__ = {**ground[k].storey.__dict__, "level": level}
            g = Ground.__new__(Ground)
            g.__dict__ = {**ground[k].__dict__, "storey": storey}
        else:
            g = ground[k] = Ground(storey)
        level.ground = g
    for k, entry in _seen(house).items():  # what shows through openings between storeys
        storeys[k]["sees"] = entry
    tour, lost = _tour(house)
    outline = house.levels[0].shape
    rooms = sum(1 for lv in house.levels for r in lv.rooms if r.group in ("room", "hall"))
    if not rooms:
        lost.append("no rooms")
    doors = [{"place": [round(float(v), 3) for v in house.local(d.place)], "face": round(float(np.arctan2(*(house.axes @ (np.sin(np.radians(d.heading)), np.cos(np.radians(d.heading))))[::-1])), 4), "width": round(d.width, 2), "high": round(d.high, 2), "z": round(d.z - z0, 3), **({"roof": True} if d.roof else {})} for d in house.doors]
    box = [round(float(v), 2) for v in np.concatenate([np.min([lv.shape.bounds for lv in house.levels], 0)[:2], np.max([lv.shape.bounds for lv in house.levels], 0)[2:]])]
    about = {"kind": "indoors", "name": house.name, "made": made, "levels": storeys, "plans": plans, "lifts": _lifts(house), "tour": tour}
    files.write(path, sections, about)
    return {"key": house.key, "name": house.name, "use": house.kind, "z": round(z0, 3), "turn": round(house.turn, 5), "box": box, "high": round(house.levels[-1].z + house.levels[-1].high - z0, 2), "storeys": sum(not lv.roof for lv in house.levels), "rooms": rooms, **_head(house), **_halls(house),
            "area": round(sum(lv.shape.area for lv in house.levels)), "doors": doors, "lost": lost, "grouped": sorted(house.spec.get("_grouped", ())), "bytes": path.stat().st_size, "outline": [[round(float(v), 1) for v in p] for p in outline.simplify(0.3).exterior.coords]}


def _lid(house: House, level) -> list:
    """What lies between a ceiling and the floor above. Nobody sees it, but without it the sun shines down through the hollow walls."""
    through = [r.shape.buffer(0.1) for r in level.rooms if r.tall > 1 or r.shaft is not None and r.shaft.kind == "stairs" and r.shaft.high > level.index]
    for i, hall in enumerate(level.halls):
        kind, tall, low = house.spec["_halls"][(level.index, i)]
        glazed = {**ROOMS[kind], **house.spec["_looks"].get(kind, {})}.get("ceiling") == "louvres"  # the sun falls in through its roof
        if glazed or low + tall - 1 > level.index:
            through.append(hall)
    return whole(level.shape.difference(union_all(through)) if through else level.shape, 0.5)


def _lifts(house: House) -> list[dict]:
    """Where the doors of every lift are, which way they look, and the storeys at which it stops, counted from the lowest."""
    result = []
    for s in house.shafts:
        stops = [k for k, lv in enumerate(house.levels) if any(w.style == "lift" and lv.rooms[w.rooms[1]].shaft is s for w in lv.ways)]
        if s.kind == "lift" and len(stops) > 1:
            result.append({"at": [round(float(v), 3) for v in s.origin + s.across * s.width / 2], "face": round(float(np.arctan2(*-s.along[::-1])), 4), "stops": stops})
    return result


def _head(house: House) -> dict:
    """Where the head of the stair stands on the roof: its height above the lowest floor and its outline."""
    top = house.levels[-1]
    return {"roof": round(top.z - house.levels[0].z, 2), "head": [[round(float(v), 2) for v in p] for p in top.shape.buffer(house.depth, join_style="mitre").exterior.coords]} if top.roof else {}


def _halls(house: House) -> dict:
    """Halls that rise above the storeys around them: height of their ceiling above the lowest floor and outline."""
    z0, top = house.levels[0].z, house.levels[-1].z + house.levels[-1].high
    tall = [(level.z + level.high * r.tall, r.shape) for level in house.levels for r in level.rooms if level.z + level.high * r.tall > top + 0.3]
    return {"halls": [[round(high - z0, 2), [[round(float(v), 2) for v in p] for p in shape.exterior.coords]] for high, shape in tall]} if tall else {}


def _seen(house: House) -> dict[int, list[int]]:
    """Storeys that must be there together, because one looks from one of them into another."""
    result, places = {}, {lv.index: k for k, lv in enumerate(house.levels)}
    for low, level in enumerate(house.levels):
        for high, door in {(places[hole[6]], hole[5]) for r in level.rooms for hole in r.holes}:
            for k in range(low + 1, high + 1) if door else (high,):  # a gallery goes down through the storeys between
                result.setdefault(k, set()).update((low, high))
            result.setdefault(low, set()).add(high)
    return {k: sorted(v - {k}) for k, v in result.items()}


def _signed(level) -> list:
    """The rooms that have a sign, in the order in which fabric.py hangs them."""
    return [level.rooms[w.rooms[1]] for w in level.ways if w.style == "lift" or w.style in ("leaf", "double") and w.rooms[1] >= 0 and level.rooms[w.rooms[1]].group in ("room", "hall", "toilet")]


def _air(house: House, level) -> bool:
    """Whether what looks like a storey from outside is the upper part of a hall, as in a theatre."""
    halls = [r.shape for lv in house.levels for r in lv.rooms if r.group == "hall" and lv.index + r.tall > level.index]
    return bool(halls) and level.shape.intersection(union_all(halls)).area > 0.4 * level.shape.area


def _tour(house: House) -> tuple[list, list]:
    """A walk for the test in the game: through the door, into a room, and up to a room on the highest storey. Also the rooms that nobody can reach."""
    levels = {lv.index: lv for lv in house.levels}
    z0 = house.levels[0].z
    lost, way = [], []
    closed = house.spec["_closed"] = []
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
                if room.group == "room" and room.shape.area < 60:
                    closed.append((levels[k], i))
    lost += [f"{lv.floor}F: no way up" for lv in house.levels if lv.index not in starts]
    lost += [f"{lv.floor}F: a stair without a way in" for lv in house.levels for s in stairs if s.low <= lv.index <= s.high and not any(r.shaft is s for r in lv.rooms)]
    inside = {lv.index: lv.floor for lv in house.levels}
    lost += [f"{lv.index - min(inside) + 1}F: seen from outside, but no stair fits" for lv in storeys(house) if lv.index > min(inside) and lv.index not in inside and not _air(house, lv)]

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
    def look_in(k: int, s):
        """From the stair through the first door to a gallery and back."""
        w = next((w for w in levels[k].ways if w.style == "gallery"), None)
        if w is None or k >= s.high:
            return
        n = np.array([-w.along[1], w.along[0]])
        n = n if levels[k].rooms[w.rooms[0]].shape.contains(Point(w.place + n * 0.5)) else -n
        spot = np.array(flights(levels[k].ground.storey, s)[0][:2])
        here = go(k, spot, w.place + n * 0.7)
        way.extend([*q, levels[k].z - z0] for q in (w.place - n * 0.9, w.place + n * 0.7))
        go(k, here, spot)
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
            look_in(k, s)
        here = np.array(steps[-1][:2])
    if levels[k].roof:
        w = levels[k].ways[0]
        out = np.array([-w.along[1], w.along[0]])
        out = out if (w.place - here) @ out > 0 else -out
        way.extend([*p, levels[k].z - z0] for p in (w.place - out * 0.9, w.place + out * 1.7))
    elif k != first:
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
