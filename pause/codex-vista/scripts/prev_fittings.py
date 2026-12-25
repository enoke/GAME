"""What every room has without anybody thinking of it: switches, sockets, blinds, vents, clocks, signs, and paper on the walls."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point

TEACH, WORK, HOME = {"classroom", "lecture", "seminar", "meeting", "computer"}, {"lab", "wetlab", "cleanlab", "workshop"}, {"dorm", "guest", "bedroom", "living"}
WET = {"toilet", "shower", "changing", "bath", "laundry", "pool"}
DESKS = {"office", "graduate", "admin", "clinic"}
# What hangs on bare walls: piece, at least, at most.
PAPER = {"classroom": (("sheet", 0, 2), ("poster", 0, 2)), "lecture": (("sheet", 0, 1), ("poster", 0, 2)), "computer": (("sheet", 1, 2), ("warning", 1, 1)), "meeting": (("small_picture", 0, 2),), "seminar": (("poster", 0, 2), ("small_picture", 0, 1)),
         "lab": (("wall_chart", 0, 2), ("warning", 1, 2), ("sheet", 1, 4), ("poster", 0, 2), ("coats", 0, 1), ("first_aid", 1, 1)), "wetlab": (("wall_chart", 0, 2), ("warning", 1, 3), ("sheet", 1, 3), ("coats", 1, 1), ("first_aid", 1, 1)),
         "cleanlab": (("warning", 1, 3), ("sheet", 0, 2)), "workshop": (("warning", 1, 3), ("wall_chart", 0, 1), ("first_aid", 1, 1), ("sheet", 0, 2)), "graduate": (("poster", 1, 4), ("sheet", 1, 5), ("calendar", 1, 1), ("wall_shelf", 0, 1)),
         "office": (("calendar", 0, 1), ("small_picture", 0, 2), ("wall_shelf", 0, 1), ("sheet", 0, 2), ("poster", 0, 1)), "admin": (("calendar", 1, 1), ("sheet", 1, 4), ("small_picture", 0, 1)), "lounge": (("framed_poster", 1, 3), ("small_picture", 0, 2)),
         "study": (("warning", 1, 1), ("poster", 0, 2)), "dorm": (("poster", 0, 2), ("mirror", 0, 1), ("towels", 0, 1)), "club": (("poster", 3, 7), ("sheet", 2, 6), ("wall_shelf", 1, 2), ("calendar", 0, 1)),
         "music": (("poster", 1, 3), ("sheet", 0, 1)), "art": (("small_picture", 2, 5), ("poster", 1, 3), ("sheet", 1, 3)), "guest": (("small_picture", 1, 2), ("mirror", 1, 1)), "bedroom": (("small_picture", 0, 2), ("calendar", 0, 1), ("poster", 0, 1)),
         "living": (("small_picture", 1, 3), ("calendar", 0, 1)), "canteen": (("framed_poster", 1, 5), ("warning", 0, 2)), "cafe": (("framed_poster", 1, 4), ("small_picture", 1, 3)), "kitchen": (("warning", 1, 2), ("sheet", 1, 3), ("first_aid", 1, 1)),
         "laundry": (("warning", 1, 1), ("sheet", 1, 2)), "shower": (("towels", 1, 2),), "clinic": (("poster", 1, 2), ("sheet", 1, 3), ("first_aid", 1, 1)), "fitness": (("framed_poster", 1, 3), ("warning", 0, 1), ("mirror", 1, 3)), "dance": (("poster", 0, 2),),
         "court": (("warning", 1, 2), ("sheet", 1, 2)), "storage": (("sheet", 0, 1),), "guard": (("sheet", 1, 3), ("calendar", 1, 1)), "library_desk": (("framed_poster", 0, 3),), "commons": (("framed_poster", 0, 3),), "shop": (("poster", 1, 4),)}
SHADES = [(0.64, 0.60, 0.50), (0.42, 0.46, 0.48), (0.58, 0.58, 0.56), (0.38, 0.44, 0.40), (0.60, 0.50, 0.36)]
CURTAINS = [(0.30, 0.34, 0.42), (0.46, 0.40, 0.30), (0.20, 0.30, 0.28), (0.44, 0.24, 0.20), (0.56, 0.54, 0.50)]


def fit(p, kind: str) -> None:
    """After the furniture, because all of this takes what is left of walls and ceiling."""
    corridor = p.room.kind == "corridor"
    whole = not p.part
    if whole and p.storey.house.spec.get("directory") and not getattr(p.storey, "directory", False):
        from .places_nthu import directory
        directory(p)
    if whole and p.high < 4.4:
        _windows(p, kind)
    if whole and kind in ("dorm", "corridor"):
        _bedroom_doors(p, kind)
    if whole and not corridor and p.room.group != "lift":
        _doors(p, kind)
        for _ in range(min(6, int(p.shape.length / 7))):
            p.hang("socket")
        if kind in TEACH or kind in DESKS and p.chance(0.5) or kind in ("lab", "library_desk", "canteen", "lounge", "guard", "admin"):
            p.hang("clock")
        if kind in ("classroom", "lecture", "seminar", "auditorium", "dance", "fitness", "court"):
            p.hang("speaker") and p.hang("speaker")
        if p.shape.area > 45 and p.storey.house.kind not in ("house", "flats") and kind not in HOME:
            p.hang("emergency_light")
        if kind in ("dorm", "guest", "bedroom", "office", "graduate", "admin", "club", "guard", "meeting") and p.high < 3.6 and _ceiling(p) != "grid":
            p.hang("aircon")
    if whole:
        more = np.clip(p.shape.length / 24, 1, 3)  # long walls hold more
        for thing, least, most in PAPER.get(kind, ()):
            for _ in range(round(p.turn.integers(least, most + 1) * more)):
                p.hang(thing, p.style["cloth"])
        for thing in () if corridor else p.walled:
            p.hang(thing, p.style["cloth"])
    if p.high < 4.4 and p.room.group != "lift":
        _above(p, kind)
    elif whole and p.high > 5.5 and _ceiling(p) in ("truss", "louvres"):
        _girders(p)


    if whole and p.storey.house.spec.get("directory"):
        _wear(p, kind)


def _wear(p, kind):
    """A chair scraped the paint, a notice came down, or a surface conduit was added."""
    look = p.storey.look(p.room)
    if not p.hung or look.get("wall") in ("tiles", "brick") or kind in WET or kind in ("theatre", "auditorium", "parking"):
        return
    sheet, turn = p.storey.sheet, p.turn
    paint = np.asarray(look.get("paint", p.storey.paint))
    world = lambda v: p.u * v[0] + p.n * v[1]
    remaining = min(10, 1 + int(p.shape.length / 13))
    for k in turn.permutation(len(p.hung)):
        a, u, n, length, taken = p.hung[k]
        if length < 1.1:
            continue
        for s in np.arange(turn.uniform(0.48, 1.10), length - 0.46, 3.85):
            choice = int(turn.integers(6))
            tape = choice in (0, 1)
            conduit = choice == 2 and kind in WORK | TEACH | DESKS | {"corridor"}
            low, high = (1.22, 1.83) if tape else (0.09, 1.14) if conduit else (0.68, 0.97)
            if any(z1 > low and z0 < high and min(x, y) < s + 0.45 and max(x, y) > s - 0.45 for x, y, z0, z1 in taken):
                continue
            o, along, front = p.o + world(a + u * s), world(u), world(n)
            def mark(x, z, width, height, colour, tilt=0.0, depth=0.004):
                def q(t, h):
                    return (*(o + along * (x + t) + front * depth), z + h + t * tilt)
                sheet.quad(q(width, 0), q(0, 0), q(0, height), q(width, height), colour, "paint")

            if tape:
                w = turn.uniform(0.23, 0.39)
                bottom = turn.uniform(1.26, 1.38)
                mark(-w / 2, bottom, w, 0.39, np.minimum(paint * 1.055, 0.9))
                for side in (-1, 1):
                    mark(side * w * 0.42 - 0.036, bottom + 0.38, 0.072, 0.018, paint * (0.88, 0.81, 0.68), side * 0.22, 0.008)
                mark(-w * 0.48, bottom, 0.042, 0.01, paint * 0.69, -0.21, 0.008)
            elif conduit:
                frame = o, along, front
                for x, width, z0, z1, depth in ((0, 0.024, 0.09, 0.98, 0.021), (0, 0.083, 0.98, 1.106, 0.042)):
                    sheet.box((x - width / 2, 0, z0), (x + width / 2, depth, z1), (0.53, 0.51, 0.44), "gloss", frame=frame, sides="xXYzZ")
                for z in (1.01, 1.06):
                    for x in (-0.013, 0.009):
                        mark(x, z, 0.005, 0.018, (0.045, 0.043, 0.041), depth=0.046)
            elif look.get("band"):
                continue
            else:
                height = turn.uniform(0.72, 0.91)
                for _ in range(int(turn.integers(3, 7))):
                    mark(turn.uniform(-0.42, 0.08), height + turn.uniform(-0.026, 0.026), turn.uniform(0.03, 0.29),
                         turn.uniform(0.003, 0.012), paint * turn.uniform(0.51, 0.83), turn.uniform(-0.06, 0.06))
            remaining -= 1
            if not remaining:
                return


def _ceiling(p) -> str:
    return p.storey.look(p.room).get("ceiling", "paint")


def _doors(p, kind: str) -> None:
    """A light switch where the hand looks for it, and the green sign above doors of rooms for many."""
    level, i = p.storey.level, p.storey.level.rooms.index(p.room)
    many = p.shape.area > 55 and p.storey.house.kind not in ("house", "flats") and kind not in HOME
    for w in level.ways:
        if i not in w.rooms or w.style not in ("leaf", "double", "entrance"):
            continue
        q, along = p._point(w.place), np.array([w.along @ p.u, w.along @ p.n])
        side = max((1, -1), key=lambda s: p.shape.buffer(0.2).contains(Point(q + along * s * (w.width / 2 + 0.6))))
        p.hang("switch", near=q + along * side * (w.width / 2 + 0.22))
        if many and p.high > w.high + 0.32:
            n = np.array([-along[1], along[0]])
            n = n if p.shape.buffer(0.01).contains(Point(q + n * 0.4)) else -n
            reach = p.shape.exterior.distance(Point(q))
            p.put("exit_sign", *(q + n * (0.04 + (reach if not p.shape.contains(Point(q)) else -reach))), float(np.degrees(np.arctan2(*n))), z=min(w.high + 0.10, p.high - 0.24) - 2.24, loose=True)


def _bedroom_doors(p, kind: str) -> None:
    """The pane above the door of a bedroom, on both sides of the wall, and the meter of its cooling, in the corridor or inside."""
    level, i = p.storey.level, p.storey.level.rooms.index(p.room)
    if not (p.style.get("panes") or "meter" in p.style):
        return
    for w in level.ways:
        if i not in w.rooms or w.style != "leaf" or "dorm" not in [level.rooms[k].kind for k in w.rooms if k >= 0] or p.high < w.high + 0.45:
            continue
        q, along = p._point(w.place), np.array([w.along @ p.u, w.along @ p.n])
        n = np.array([-along[1], along[0]])
        n = n if p.shape.buffer(0.01).contains(Point(q + n * 0.4)) else -n
        reach = p.shape.exterior.distance(Point(q))
        face = q + n * (0.003 + (reach if not p.shape.contains(Point(q)) else -reach))
        look = float(np.degrees(np.arctan2(*n)))
        if p.style.get("panes"):
            p.put("transom", *face, look, z=w.high + 0.09, scale=(w.width, 1, min(1.0, (p.high - w.high - 0.16) / 0.43)), loose=True)
        spot = face - along * (w.width / 2 + 0.24)  # the number of the room hangs on the other side
        if p.style.get("meter") == kind and p.high > 2.72 and p.shape.buffer(0.02).contains(Point(spot + n * 0.1)) and all(np.hypot(*(p._point(v.place) - spot)) > v.width / 2 + 0.16 for v in level.ways if v is not w):
            p.hang("meter", near=spot)


def _windows(p, kind: str) -> None:
    """Blinds as people left them, curtains where they sleep, and what stands on the sill."""
    i = p.storey.level.rooms.index(p.room)
    if kind in WET or kind in ("storage", "plant", "store", "stairs", "corridor", "shop", "atrium", "lobby", "parking", "hallroom"):
        return
    habit, home = p.pick([0.10, 0.10, 0.35, 0.55, 0.8, 1.0]), kind in HOME
    colour = p.style.get("curtain") or p.pick(CURTAINS) if home else p.style["shade"]
    for (a, b, z0, z1), deep in zip(p.storey.glass[i], p.storey.sills[i]):
        a, b = p._point(a), p._point(b)
        long = float(np.hypot(*(b - a)))
        if long < 0.5 or z1 - z0 < 0.6:
            continue
        u = (b - a) / long
        n = np.array([-u[1], u[0]])
        look = float(np.degrees(np.arctan2(*n)))
        if home:
            top = min(z1 + 0.10, p.high - 0.04)
            low = 0.04 if z0 < 0.35 else z0 - 0.18
            share = p.turn.uniform(0.14, 0.30) if p.chance(0.7) else 0.5
            p.put("curtain_rail", *((a + b) / 2 + n * 0.075), look, z=top, scale=(long + 0.16, 1, 1), loose=True)
            for s, end in ((1, a), (-1, b)):
                p.put("curtain", *(end + u * s * long * share / 2 + n * 0.075), look, colour, top - 0.01, (long * share + 0.06, 1, top - low), loose=True)
        else:
            off = -0.045 if deep > 0.11 else 0.05
            count = max(1, round(long / 1.7))
            for k in range(count):
                drop = float(np.clip(habit + p.turn.normal(0, 0.05) if p.chance(0.8) else p.turn.uniform(0.08, 1), 0.06, 1)) * (z1 - z0 - 0.10)
                c, w = a + u * long * (k + 0.5) / count + n * off, long / count - 0.03
                p.put("roller", *c, look, z=z1 - 0.04, scale=(w, 1, 1), loose=True)
                p.put("blind", *c, look, colour, z1 - 0.045, (w - 0.05, 1, drop), loose=True)
                p.put("blind_bar", *c, look, z=z1 - 0.045 - drop, scale=(w - 0.05, 1, 1), loose=True)
        if deep > 0.13 and 0.5 < z0 < 1.3 and kind in ("office", "graduate", "dorm", "club", "admin", "lounge", "bedroom", "living", "art") and p.chance(0.45):
            for _ in range(int(p.turn.integers(1, 4))):
                p.put(p.pick(["cactus", "cactus", "books", "orchid", "bottle", "plush"]), *(a + u * p.turn.uniform(0.2, long - 0.2) - n * deep * 0.5), p.turn.uniform(0, 360), p.pick(CURTAINS), z0, loose=True)


def _above(p, kind: str) -> None:
    """Under the ceiling: where cold air comes from, what smells smoke, how the net gets here."""
    ceiling = _ceiling(p)
    small = p.shape.area < 9
    if kind in HOME or kind in WET or kind == "corridor":
        if kind == "corridor":
            _along(p, ceiling)
        elif not small:
            if kind == "dorm":
                p.over("fan", 40, 1, 0.5)
            p.over("detector", 40, 1)
        return
    if ceiling in ("grid", "panel", "acoustic"):
        if kind in TEACH and kind != "meeting" and p.style["fans"] and ceiling == "grid" and p.storey.house.kind != "library":
            p.over("fan", 20, 6, 0.9)
        elif p.wide * p.deep > 26:
            p.over("cassette", 42, 8, 0.85)
        else:
            p.over("vent", 16, 2, 0.6)
    elif kind in WORK and p.deep > 3:
        run = p.pick(["cable_tray", "air_duct", "pipes"])
        x = p.x0 + p.wide * p.pick([0.25, 0.75])
        for k in range(int(p.deep - 0.1)):
            p.put(run, x, p.y0 + (p.deep - int(p.deep - 0.1)) / 2 + 0.5 + k, 90, z=p.high, loose=True)
    p.over("detector", 45, 6, 0.4)
    p.over("sprinkler", 14, 12, 0.35)
    if kind in TEACH or kind in WORK or kind in ("graduate", "canteen", "commons", "reading", "stacks", "lounge", "cafe"):
        p.over("access_point", 200, 2, 0.4)
    if kind in ("computer", "lab", "cleanlab", "shop", "library_desk", "canteen", "guard"):
        p.over("dome", 120, 2, 0.4)


def _girders(p) -> None:
    """What carries the roof of a hall, across its shorter side, between the lamps."""
    x0, y0, x1, y1 = p.shape.bounds
    flat = x1 - x0 >= y1 - y0
    long, across = max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0)
    n, m = max(2, round(long / 5.5)), max(1, round(across / 3.0))
    for k in range(1, n):
        for j in range(m):
            s, t = long * k / n, across * (j + 0.5) / m
            q = (x0 + s, y0 + t) if flat else (x0 + t, y0 + s)
            if p.shape.contains(Point(q)):
                p.put("truss", *q, 90 if flat else 0, z=p.high, scale=(across / m / 3.0, 1, 1), loose=True)


def _along(p, ceiling: str) -> None:
    """Corridors: signs to the stairs, an alarm, detectors in a line, cables where nobody has hidden them."""
    level, i = p.storey.level, p.storey.level.rooms.index(p.room)
    for w in level.ways:
        if i not in w.rooms:
            continue
        other = w.rooms[0] if w.rooms[1] == i else w.rooms[1]
        if (other < 0 or level.rooms[other].group == "stairs") and p.high > w.high + 0.30 and p.storey.house.kind != "house":
            q, along = p._point(w.place), np.array([w.along @ p.u, w.along @ p.n])
            n = np.array([-along[1], along[0]])
            n = n if p.shape.buffer(0.01).contains(Point(q + n * 0.5)) else -n
            reach = p.shape.exterior.distance(Point(q))
            p.put("exit_sign", *(q + n * (0.04 + (reach if not p.shape.contains(Point(q)) else -reach))), float(np.degrees(np.arctan2(*n))), z=min(w.high + 0.08, p.high - 0.22) - 2.24, loose=True)
    for _ in range(1 + int(p.shape.length / 90)):
        p.hang("alarm")
        p.hang("emergency_light")
        p.hang("switch")
    for _ in range(int(p.shape.length / 10)):
        p.hang(p.pick([*p.walled, *p.walled, "sheet", "poster"]))
    lamps = [p._point(v[:2]) for v in p.storey.lamps]
    for line in level.lines:
        path = line.path.intersection(p.inner)
        for piece in getattr(path, "geoms", [path]):
            if piece.geom_type != "LineString" or piece.length < 2:
                continue
            for k, s in enumerate(np.arange(1.2, piece.length - 0.5, 4.5)):
                q = p._point(piece.interpolate(s).coords[0])
                if all(np.hypot(*(q - v)) > 0.75 for v in lamps):
                    p.put(("detector", "sprinkler", "sprinkler", "dome")[k % 4], *q, 0, z=p.high, loose=True)
            runs = p.style.get("runs") or (("cable_tray", "pipes", "cable_tray") if p.storey.house.kind in ("science", "chemistry", "engineering", "computing", "cleanroom", "halls") and line.width > 1.9 else ())
            if ceiling in ("concrete", "paint") and runs:
                a, b = (p._point(piece.interpolate(s).coords[0]) for s in (0, min(1.0, piece.length)))
                u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
                n = np.array([-u[1], u[0]]) * (line.width / 2 - 0.42)
                if piece.length < 1.02 * np.hypot(*(np.array(piece.coords[-1]) - piece.coords[0])):  # straight
                    run = p.pick(runs)
                    for s in np.arange(0.5, piece.length - 0.4, 1.0):
                        c = a + u * s
                        if p.shape.buffer(-0.2).contains(Point(c + n)):
                            p.put(run, *(c + n), float(np.degrees(np.arctan2(*np.array([-u[1], u[0]])))), z=p.high, loose=True)
