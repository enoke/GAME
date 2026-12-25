"""What kinds of house there are, which rooms they hold and how large these are.

Widths are taken along the corridor. Everything here is a plausible average of campus buildings in Taiwan;
houses that people know have their own entries with the landmark they belong to.
"""

from __future__ import annotations

import numpy as np
from shapely import union_all
from shapely.geometry import LineString, Point, Polygon, box

from . import themes
from .house import House, whole

# width: least, usual, largest along the corridor. deep: least depth. door: leaf, double, wide (no leaf), open.
# floor, wall, ceiling and furniture are read by fabric.py and furnish.py.
ROOMS: dict[str, dict] = {
    "corridor": dict(name="走廊", floor="terrazzo", band=True, ceiling="grid"),
    "stairs": dict(name="樓梯", floor="terrazzo", band=True, ceiling="paint"),
    "lift": dict(name="電梯", floor="rubber"),
    "toilet": dict(name="廁所", width=(2.0, 3.2, 4.0), deep=2.0, floor="tiles", wall="tiles", ceiling="panel", two=False),
    "classroom": dict(name="教室", width=(7.4, 9.2, 12.0), deep=5.8, floor="terrazzo", band=True, ceiling="grid"),
    "lecture": dict(name="階梯教室", width=(11.0, 15.0, 20.0), deep=8.0, floor="vinyl", band=True, ceiling="grid", door="double"),
    "seminar": dict(name="研討室", width=(5.0, 6.8, 8.6), deep=4.2, floor="carpet", ceiling="grid"),
    "computer": dict(name="電腦教室", width=(7.4, 10.0, 13.0), deep=5.8, floor="vinyl", ceiling="grid"),
    "lab": dict(name="實驗室", width=(6.2, 8.4, 11.5), deep=5.0, floor="vinyl", ceiling="grid"),
    "wetlab": dict(name="實驗室", width=(6.2, 8.4, 11.5), deep=5.0, floor="epoxy", ceiling="grid"),
    "cleanlab": dict(name="製程實驗室", width=(7.0, 9.6, 13.0), deep=5.0, floor="epoxy", ceiling="panel"),
    "graduate": dict(name="研究生室", width=(5.0, 6.8, 9.0), deep=4.0, floor="vinyl", ceiling="grid"),
    "office": dict(name="研究室", width=(2.7, 3.4, 4.8), deep=3.0, floor="vinyl", ceiling="grid"),
    "admin": dict(name="辦公室", width=(5.0, 8.2, 13.0), deep=3.6, floor="vinyl", ceiling="grid"),
    "meeting": dict(name="會議室", width=(4.8, 7.0, 9.5), deep=3.8, floor="carpet", ceiling="grid"),
    "lounge": dict(name="交誼廳", width=(4.5, 7.0, 12.0), deep=2.6, floor="vinyl", ceiling="grid", door="wide", two=False),
    "study": dict(name="自習室", width=(5.0, 8.0, 14.0), deep=3.8, floor="vinyl", ceiling="grid"),
    "storage": dict(name="儲藏室", width=(1.6, 2.6, 6.0), deep=1.4, floor="concrete", ceiling="paint", two=False),
    "plant": dict(name="機房", width=(3.0, 5.0, 9.0), deep=2.4, floor="concrete", ceiling="paint", two=False),
    "workshop": dict(name="實習工場", width=(7.0, 12.0, 20.0), deep=5.0, floor="epoxy", ceiling="paint", door="double"),
    "dorm": dict(name="寢室", width=(2.8, 3.5, 4.6), deep=4.0, floor="tiles_warm", ceiling="paint"),
    "laundry": dict(name="洗衣間", width=(2.4, 3.6, 6.0), deep=2.4, floor="tiles", ceiling="paint", door="wide", two=False),
    "shower": dict(name="浴室", width=(2.8, 4.0, 7.0), deep=2.6, floor="tiles", wall="tiles", ceiling="panel", two=False),
    "guest": dict(name="客房", width=(3.0, 3.8, 5.0), deep=4.6, floor="carpet", ceiling="paint", two=False),
    "club": dict(name="社團辦公室", width=(3.4, 5.0, 8.0), deep=3.2, floor="vinyl", ceiling="paint"),
    "music": dict(name="琴房", width=(2.4, 3.0, 4.4), deep=2.6, floor="wood", ceiling="grid"),
    "art": dict(name="創作教室", width=(6.0, 9.0, 13.0), deep=4.6, floor="concrete", ceiling="paint"),
    "exhibition": dict(name="展覽室", width=(6.0, 10.0, 18.0), deep=4.0, floor="wood", ceiling="paint", door="wide"),
    "clinic": dict(name="診間", width=(2.8, 3.6, 5.0), deep=3.0, floor="vinyl", ceiling="grid"),
    "shop": dict(name="便利商店", width=(6.0, 9.0, 16.0), deep=4.0, floor="tiles", ceiling="grid", door="wide", two=False),
    "cafe": dict(name="咖啡廳", width=(6.0, 9.0, 16.0), deep=4.0, floor="wood", ceiling="paint", door="wide", two=False),
    "canteen": dict(name="學生餐廳", width=(9.0, 14.0, 30.0), deep=6.0, floor="tiles", ceiling="grid", door="wide"),
    "kitchen": dict(name="廚房", width=(4.0, 7.0, 12.0), deep=3.4, floor="tiles", wall="tiles", ceiling="panel"),
    "stacks": dict(name="書庫", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "reading": dict(name="閱覽區", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "commons": dict(name="學習共享空間", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "periodicals": dict(name="期刊區", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "library_desk": dict(name="流通服務區", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "court": dict(name="球場", floor="wood", ceiling="truss", door="double"),
    "badminton": dict(name="羽球場", floor="wood", ceiling="truss", door="double"),
    "tabletennis": dict(name="桌球室", width=(7.0, 12.0, 24.0), deep=6.0, floor="wood", ceiling="paint", door="double"),
    "tennis": dict(name="網球場", floor="court", ceiling="truss", door="double"),
    "pool": dict(name="游泳池", floor="mosaic", wall="tiles", ceiling="truss", door="double"),
    "fitness": dict(name="健身房", width=(6.0, 10.0, 18.0), deep=5.0, floor="rubber", ceiling="paint"),
    "dance": dict(name="韻律教室", width=(7.0, 11.0, 18.0), deep=5.0, floor="wood", ceiling="paint"),
    "changing": dict(name="更衣室", width=(3.0, 4.6, 8.0), deep=3.0, floor="tiles", wall="tiles", ceiling="panel", two=False),
    "theatre": dict(name="禮堂", floor="wood", ceiling="acoustic", door="double"),
    "auditorium": dict(name="國際會議廳", floor="carpet", ceiling="acoustic", door="double"),
    "terminals": dict(name="電腦共學區", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "media": dict(name="視聽區", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "display": dict(name="主題書展", width=(8.0, 14.0, 30.0), deep=5.0, floor="carpet", ceiling="grid", door="wide"),
    "carrel": dict(name="研究小間", width=(1.9, 2.4, 3.2), deep=1.8, floor="carpet", ceiling="grid", two=False),
    "atrium": dict(name="中庭", floor="terrazzo", ceiling="truss", door="wide"),
    "lobby": dict(name="大廳", floor="terrazzo", ceiling="grid", door="wide"),
    "hallroom": dict(name="實驗大廳", floor="epoxy", ceiling="truss", door="double"),
    "store": dict(name="倉庫", floor="concrete", ceiling="truss", door="double"),
    "parking": dict(name="機車停車區", floor="concrete", ceiling="paint", door="wide"),
    "living": dict(name="客廳", width=(3.4, 4.6, 7.0), deep=2.8, floor="tiles_warm", ceiling="paint", door="wide", two=False),
    "bedroom": dict(name="臥室", width=(2.7, 3.4, 4.6), deep=2.6, floor="wood", ceiling="paint", two=False),
    "dining": dict(name="餐廚", width=(2.7, 3.6, 5.5), deep=2.6, floor="tiles_warm", ceiling="paint", two=False),
    "bath": dict(name="浴室", width=(1.6, 2.0, 2.6), deep=1.6, floor="tiles", wall="tiles", ceiling="panel", two=False),
    "booth": dict(name="小吃攤", floor="tiles", ceiling="paint"),
    "guard": dict(name="警衛室", floor="vinyl", ceiling="paint"),
}
VIEWS = {"court", "badminton", "pool", "tennis", "hallroom", "atrium", "gym", "practice"}  # halls that upper storeys look into
CLOSED = {"toilet", "bath", "shower", "lift", "stairs", "changing"}  # nobody walks through these into another room

BASE = dict(corridor=2.4, least=5.4, single=9.6, ring=25.5, room=8.6, alone=70.0, lobby=6.0)
_teaching = dict(BASE, ground=[("admin", 1), ("classroom", 2), ("meeting", 1), ("classroom", 1), ("lounge", 1)], middle=[("classroom", 3), ("seminar", 1), ("office", 3), ("computer", 1)], top=[("graduate", 1), ("office", 5), ("meeting", 1), ("seminar", 1)])
KINDS: dict[str, dict] = {
    "teaching": _teaching,
    "science": dict(BASE, ground=[("admin", 1), ("lab", 1), ("classroom", 2), ("workshop", 1), ("lab", 1)], middle=[("lab", 2), ("office", 3), ("graduate", 1), ("classroom", 1), ("lab", 1)], top=[("lab", 2), ("office", 4), ("graduate", 1), ("meeting", 1)]),
    "chemistry": dict(BASE, ground=[("admin", 1), ("wetlab", 1), ("classroom", 2), ("storage", 1), ("wetlab", 1)], middle=[("wetlab", 2), ("office", 3), ("graduate", 1), ("wetlab", 1)], top=[("wetlab", 2), ("office", 3), ("graduate", 1), ("meeting", 1)]),
    "engineering": dict(BASE, ground=[("workshop", 1), ("admin", 1), ("classroom", 1), ("lab", 1)], middle=[("classroom", 2), ("lab", 2), ("office", 4), ("graduate", 1)], top=[("lab", 1), ("office", 5), ("graduate", 2), ("meeting", 1)]),
    "computing": dict(BASE, ground=[("admin", 1), ("computer", 1), ("classroom", 2), ("lounge", 1)], middle=[("computer", 1), ("classroom", 1), ("graduate", 2), ("office", 4), ("seminar", 1)], top=[("graduate", 2), ("office", 5), ("meeting", 1)]),
    "cleanroom": dict(BASE, ground=[("admin", 1), ("cleanlab", 2), ("plant", 1), ("meeting", 1)], middle=[("cleanlab", 1), ("lab", 1), ("office", 3), ("graduate", 1)], top=[("lab", 1), ("office", 4), ("graduate", 1), ("meeting", 1)]),
    "offices": dict(BASE, corridor=2.2, ground=[("admin", 3), ("meeting", 1), ("lounge", 1)], middle=[("admin", 2), ("meeting", 1), ("office", 2)], top=[("admin", 1), ("office", 3), ("meeting", 2)]),
    "incubator": dict(BASE, ground=[("admin", 2), ("cafe", 1), ("meeting", 1)], middle=[("admin", 2), ("lab", 1), ("meeting", 1)], top=[("admin", 2), ("lab", 1), ("lounge", 1)]),
    "dormitory": dict(BASE, corridor=1.9, least=5.0, single=8.6, ring=23.0, room=6.6, lobby=5.0, ground=[("lounge", 1), ("dorm", 5), ("laundry", 1), ("study", 1), ("shower", 1), ("dorm", 6)],
                      middle=[("shower", 1), ("dorm", 7), ("laundry", 1), ("dorm", 9)], top=[("shower", 1), ("dorm", 7), ("lounge", 1), ("dorm", 9)]),
    "guesthouse": dict(BASE, corridor=1.8, least=5.0, single=8.6, ring=23.0, room=7.0, lobby=6.0, ground=[("lounge", 1), ("admin", 1), ("meeting", 1), ("guest", 4)], middle=[("guest", 12), ("storage", 1)], top=[("guest", 12), ("storage", 1)]),
    "flats": dict(BASE, corridor=1.6, least=4.6, single=7.4, ring=99.0, alone=36.0, lift=False, toilets=False, lobby=2.4, ground=[("living", 1), ("dining", 1), ("bath", 1), ("bedroom", 2)], middle=[("living", 1), ("bedroom", 2), ("bath", 1), ("dining", 1), ("bedroom", 1)], top=[("bedroom", 2), ("bath", 1), ("living", 1)]),
    "house": dict(BASE, corridor=1.3, least=4.2, single=6.6, ring=99.0, alone=30.0, lift=False, toilets=False, lobby=1.8, ground=[("living", 1), ("dining", 1), ("bath", 1), ("bedroom", 1)], middle=[("bedroom", 2), ("bath", 1), ("bedroom", 1)], top=[("bedroom", 2), ("bath", 1), ("storage", 1)]),
    "clubs": dict(BASE, corridor=2.0, ground=[("club", 4), ("meeting", 1), ("dance", 1)], middle=[("club", 5), ("music", 2), ("meeting", 1)], top=[("club", 5), ("art", 1)]),
    "arts": dict(BASE, ground=[("exhibition", 1), ("art", 1), ("admin", 1)], middle=[("art", 2), ("music", 4), ("classroom", 1), ("office", 2)], top=[("art", 1), ("office", 3), ("seminar", 1)]),
    "clinic": dict(BASE, corridor=2.0, ground=[("clinic", 3), ("lounge", 1), ("admin", 1)], middle=[("office", 3), ("meeting", 1), ("clinic", 2)], top=[("office", 3), ("meeting", 1)]),
    "plant": dict(BASE, corridor=2.0, lift=False, alone=200.0, single_room="plant", ground=[("plant", 2), ("admin", 1), ("lab", 1)], middle=[("plant", 2), ("storage", 1), ("lab", 1)], top=[("plant", 1), ("storage", 1), ("admin", 1)]),
    "canteen": dict(BASE, mode="open", strip=7.6, open=["canteen", "canteen", "commons"], ground=[("kitchen", 1), ("shop", 1), ("storage", 1)], middle=[("kitchen", 1), ("storage", 1), ("admin", 1)], top=[("lounge", 1), ("admin", 1)]),
    "library": dict(BASE, mode="open", strip=9.0, open=["library_desk", "periodicals", "reading", "stacks"], ground=[("admin", 1), ("lounge", 1), ("meeting", 1)], middle=[("seminar", 2), ("admin", 1), ("study", 1)], top=[("seminar", 1), ("study", 1), ("admin", 1)]),
    "museum": dict(BASE, mode="open", strip=6.6, open=["exhibition"], ground=[("shop", 1), ("storage", 1)], middle=[("office", 2), ("storage", 1)], top=[("office", 2), ("meeting", 1)]),
    "parking": dict(BASE, mode="open", strip=6.4, open=["parking"], lift=False, ground=[("guard", 1), ("storage", 1)], middle=[("storage", 1), ("plant", 1)], top=[("storage", 1)]),
    "sports": dict(BASE, mode="hall", strip=7.0, hall="court", lift=False, ground=[("admin", 1), ("changing", 2), ("storage", 1), ("fitness", 1)], middle=[("fitness", 1), ("dance", 1), ("admin", 1)], top=[("dance", 1), ("tabletennis", 1), ("storage", 1)]),
    "theatre": dict(BASE, mode="hall", strip=7.0, hall="theatre", lift=False, ground=[("admin", 1), ("storage", 1), ("lounge", 1)], middle=[("admin", 1), ("plant", 1)], top=[("plant", 1)]),
    "halls": dict(BASE, mode="hall", strip=6.4, hall="hallroom", lift=False, ground=[("admin", 1), ("lab", 1), ("storage", 1)], middle=[("lab", 1), ("office", 2), ("graduate", 1)], top=[("office", 3), ("meeting", 1)]),
    "booth": dict(BASE, alone=200.0, single_room="booth", lift=False, toilets=False, ground=[("booth", 1)], middle=[("storage", 1)], top=[("storage", 1)]),
    "guard": dict(BASE, alone=90.0, single_room="guard", lift=False, toilets=False, ground=[("guard", 1), ("storage", 1)], middle=[("guard", 1)], top=[("guard", 1)]),
    "shed": dict(BASE, alone=400.0, single_room="store", lift=False, toilets=False, ground=[("storage", 1), ("plant", 1)], middle=[("storage", 1)], top=[("storage", 1)]),
}


def alone(house: House, level, spec: dict) -> str:
    """The use of a house, or a storey, that is one single room."""
    return spec.get("single_room") or {"dormitory": "lounge", "house": "living", "flats": "living", "offices": "admin", "clubs": "club", "arts": "art", "clinic": "clinic"}.get(house.kind, "seminar" if level.shape.area > 20 else "storage")


BACK = {"dormitory": "study", "guesthouse": "lounge", "house": "bedroom", "flats": "bedroom", "clubs": "club", "arts": "art", "offices": "meeting", "library": "study", "clinic": "storage", "sports": "storage",
        "theatre": "storage", "museum": "storage", "canteen": "storage", "parking": "storage", "plant": "storage", "booth": "storage", "guard": "storage", "shed": "storage"}
for _kind, _back in BACK.items():
    KINDS[_kind]["back"] = _back


def back_room(area: float, spec: dict) -> str:
    """The use of a room without a corridor, behind another one."""
    return "storage" if area < 16 else spec.get("back", "graduate")


def _mix(spec: dict, level, count: int) -> list[str]:
    """The rooms of a storey in the order in which they are handed out."""
    own = spec["_floors"].get(level.index)
    rank = level.index - spec["_first"]
    rows = own or (spec["ground"] if rank <= 0 else spec["top"] if count > 2 and rank >= max(2, round(count * 0.55)) else spec["middle"])
    return [kind for kind, times in rows for _ in range(times)]


def cut(house: House, level, strip, spec: dict, turn: np.random.Generator, count: int) -> list:
    """Divide a strip into rooms, the walls between them at the piers of the facade."""
    from .plan import Room
    if strip.depth < 1.3 or strip.shape.area < 2.0:
        return []
    mix = _mix(spec, level, count)
    state = spec["_next"]
    key = (level.index,)
    start = state.get(key, 0 if level.index <= spec["_first"] else int(turn.integers(len(mix))))  # the storey with the entrance keeps its order
    due = spec["_due"].setdefault(level.index, []) if spec.get("ordered") else None  # each room of the list once, whatever does not fit here waits for the next row
    result = []
    lo, hi = strip.t0, strip.t1
    first_wall, last_wall = max(lo + 1.6, 1.4), strip.edge - 1.4  # each room needs a piece of the corridor for its door
    at, tries = lo, 0
    while hi - at > 0.4:
        left = hi - at
        chosen = None
        if due == []:
            due.extend(mix)
        for step in range(len(mix if due is None else due)):
            kind = mix[(start + step) % len(mix)] if due is None else due[step]
            low, usual, high, deep = spec.get("sizes", {}).get(kind) or (*ROOMS[kind].get("width", (3.0, 6.0, 12.0)), ROOMS[kind].get("deep", 2.0))
            if strip.depth >= deep and low <= left + 0.05:
                chosen = kind, low, usual, high
                start += step + 1
                due and due.pop(step)
                break
        if chosen is None:
            kind = "storage" if left < 2.7 or strip.depth < 3.0 or left * strip.depth < 9 else "office" if house.kind not in ("house", "flats", "dormitory", "guesthouse") else "storage"
            chosen = (kind, 1.4, left, max(left, 6.0)) if left < 8.0 else (kind, 3.0, 4.8, 6.4)  # not one store as long as the corridor
        kind, low, usual, high = chosen
        if left <= high * 1.15 and (left < usual * 1.6 or left - usual < 2.6):
            end = hi
        else:
            end = strip.snap(at + usual, min(usual - low, high - usual, 1.9) + 0.05)
            if hi - end < 2.5:
                end = hi if left <= high * 1.3 else strip.snap(at + left / 2, 1.0)
        end = max(end, first_wall) if at < first_wall else end
        if end > last_wall:
            end = hi
        shape = strip.cell(at, end).intersection(strip.shape)
        parts = whole(shape, 1.0)
        if parts:
            room = Room(parts[0], kind, beside=(strip.a, strip.u, strip.n))
            result += _deep(room, strip, at, end, spec, house)
        at = end
    state[key] = start
    return _shared_baths(result, strip) if spec.get("shared") else result


BATH = 2.1, 2.4  # depth and width of a bathroom between two bedrooms


def _shared_baths(rooms: list, strip) -> list:
    """Two bedrooms side by side give up a corner each for the bathroom between them, by the corridor; both have a door to it."""
    from .plan import Room
    result = []
    while rooms:
        room, near = rooms[0], rooms[1] if len(rooms) > 1 else None
        along = [(np.asarray(r.shape.exterior.coords)[:, :2] - strip.a) @ strip.u for r in rooms[:2]]
        if near is None or room.kind != "dorm" or near.kind != "dorm" or strip.depth < BATH[0] + 3.4 or min(np.ptp(t) for t in along) < 2.7:
            result.append(rooms.pop(0))
            continue
        middle = along[0].max()
        cell = strip.cell(middle - BATH[1] / 2, middle + BATH[1] / 2, -2.6, BATH[0])
        bath = whole(union_all([room.shape, near.shape]).intersection(cell))[0]
        room.shape, near.shape = (whole(r.shape.difference(cell))[0] for r in (room, near))
        result += [room, Room(bath, "bath", beside=room.beside), near]
        rooms = rooms[2:]
    return result


def _deep(room, strip, t0: float, t1: float, spec: dict, house: House) -> list:
    """Rooms much deeper than wide get a second one behind them."""
    from .plan import Room
    x = (np.asarray(room.shape.exterior.coords)[:, :2] - strip.a) @ strip.n
    deep, wide = float(x.max()), t1 - t0
    most = {"office": 8.6, "dorm": 10.6, "guest": 9.4, "storage": 6.5, "clinic": 7.0, "bedroom": 6.5, "bath": 3.4, "living": 9.0, "dining": 7.0, "music": 5.5, "club": 9.5, "laundry": 7.5}.get(room.kind, 13.5)
    if deep <= most:
        return [room]
    front = min(most * 0.8, deep - 3.0)
    behind = whole(room.shape.intersection(strip.cell(t0 - 1, t1 + 1, front)), 1.0)
    before = whole(room.shape.intersection(strip.cell(t0 - 1, t1 + 1, -1.0, front)), 1.0)
    if not behind or not before:
        return [room]
    kind = {"dorm": "bath", "guest": "bath", "office": "storage", "bedroom": "bedroom", "bath": "bath", "living": "bedroom", "dining": "storage", "club": "storage"}.get(room.kind, back_room(behind[0].area, spec))
    if kind == "bath" and behind[0].area > 14:
        kind = back_room(behind[0].area, spec)
    if room.kind in CLOSED:  # a bath is no way through
        return [Room(whole(room.shape)[0], "bedroom" if house.kind in ("house", "flats") else "storage", beside=room.beside)]
    return [Room(before[0], room.kind, beside=room.beside), Room(behind[0], kind, beside=room.beside)]


# ---------------------------------------------------------------- large rooms

def carve(house: House, levels: list, spec: dict, entries: list) -> None:
    """Take the halls and open floors out of the storeys before corridors are drawn."""
    from .plan import Line, fill
    spec["_halls"], spec["_next"], spec["_due"] = {}, {}, {}
    def take(level, shape, kind: str, tall: int, low: int) -> None:
        spec["_halls"][(level.index, len(level.halls))] = (kind, tall, low)
        level.halls.append(shape)
    spec["_first"] = min((e[0] for e in entries), default=levels[0].index)
    for own in spec["_rooms"]:  # places of its own: dict(level, kind, ring in metres of the builder, tall). void: nobody gets there
        shape = house.local_shape(Polygon(own["ring"]))
        for level in levels:
            if own["level"] <= level.index < own["level"] + own.get("tall", 1):
                part = whole(shape.intersection(level.shape).difference(union_all([h.buffer(0.001) for h in level.halls])), 4.0)
                if part and own["kind"] == "void":
                    level.shape = whole(level.shape.difference(shape))[0]
                elif part:
                    take(level, part[0], own["kind"], own.get("tall", 1), own["level"])
    if "mode" not in spec:
        return
    base = next((lv for lv in levels if lv.index == spec["_first"]), levels[0])
    x0, y0, x1, y1 = fill(base.shape, 10.0, 3.0, 1, merge=0.8, full=0.93)[0]
    s, w = spec["strip"], spec["corridor"]
    sides = {"x0": (x0, 0, 1), "x1": (x1, 0, -1), "y0": (y0, 1, 1), "y1": (y1, 1, -1)}
    place = np.array(entries[0][1]) if entries else np.array([x0, y0])
    if "side" in spec:  # a compass direction
        a = np.radians(spec["side"])
        look = house.axes @ np.array([np.sin(a), np.cos(a)])
        side = max(sides, key=lambda k: look[sides[k][1]] * -sides[k][2])
    else:
        side = min(sides, key=lambda k: abs(place[sides[k][1]] - sides[k][0]))
        across = (x1 - x0) if side[0] == "x" else (y1 - y0)
        if across - s < 0.5 * min(x1 - x0, y1 - y0) + 4 and (y1 - y0 if side[0] == "x" else x1 - x0) > across + 4:  # too narrow, take the nearer end
            pair = ("y0", "y1") if side[0] == "x" else ("x0", "x1")
            side = min(pair, key=lambda k: abs(place[sides[k][1]] - sides[k][0]))
    c, axis, inward = sides[side]
    wall = c + inward * s
    big = 1000.0
    def part_of(shape, keep: bool):
        lo, hi = (-big, wall) if (inward > 0) == keep else (wall, big)
        return shape.intersection(box(lo, -big, hi, big) if axis == 0 else box(-big, lo, big, hi))
    middle = wall - inward * w / 2
    for level in levels:
        free = level.shape.difference(union_all([h.buffer(0.001) for h in level.halls])) if level.halls else level.shape
        rows, rest = part_of(free, True), part_of(free, False)
        stairs = len(levels) > 1
        if not whole(rows, 14.0) or not whole(rest, 14.0):
            continue
        if spec["mode"] == "hall":
            if level.index > base.index:
                if whole(rest.intersection(hall_shape), 1.0):
                    level.shape = whole(rows)[0]
            elif level.index == base.index:
                hall_shape = whole(rest)[0]
                tall = sum(1 for lv in levels if lv.index >= base.index)
                take(level, hall_shape, spec["hall"], tall, base.index)
                level.shape = union_all([whole(rows)[0].buffer(0.001), *(h.buffer(0.001) for h in level.halls)])
            else:
                continue
        else:
            names = spec["open"]
            kind = names.get(level.index - levels[0].index + 1) if isinstance(names, dict) else names[min(max(level.index - base.index, 0), len(names) - 1)]  # by storey, or from the entrance up
            if kind is None:  # a storey of plain rooms
                continue
            for part in whole(rest, 14.0):
                take(level, part, kind, 1, level.index)
        b = rows.bounds
        path = LineString([(middle, b[1]), (middle, b[3])]) if axis == 0 else LineString([(b[0], middle), (b[2], middle)])
        level.lines = [Line(path, w, rows)]


# ---------------------------------------------------------------- names

def name_rooms(house: House, spec: dict) -> None:
    """Numbers as on Taiwanese campuses: the storey, then two digits along the corridor."""
    lowest = min((lv.index for lv in house.levels), default=0)
    own, given = spec.get("names", {}), {}
    for level in house.levels:
        floor = level.index - lowest + 1
        level.floor = floor
        rooms = sorted((r for r in level.rooms if r.group in ("room", "hall")), key=lambda r: (round(r.shape.centroid.y / 9.0), r.shape.centroid.x) if spec.get("rows") else (round(r.shape.centroid.x / 2.0), r.shape.centroid.y))
        for i, room in enumerate(rooms):
            room.number = f"{floor}{i + 1:02d}"
            label = own.get((floor, room.kind)) or own.get(room.kind) or ROOMS[room.kind]["name"]
            if isinstance(label, tuple):  # several names, one after the other through the house
                given[room.kind] = given.get(room.kind, -1) + 1
                label = label[given[room.kind] % len(label)]
            room.label = label
        sexes = int(floor <= spec.get("men", 0))
        for room in level.rooms:
            if room.kind == "toilet":
                room.label = ("女廁", "男廁")[sexes % 2] if spec.get("both", True) else "廁所"
                sexes += 1
            elif room.group in ("stairs", "corridor", "lift"):
                room.label = ROOMS[room.kind]["name"]
        themes.name(house, level)
