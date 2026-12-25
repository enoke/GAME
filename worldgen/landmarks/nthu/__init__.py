"""國立清華大學 in Hsinchu: gate, lake, lawn, institutes, dormitories, gardens and works of art, as they stood in 2026."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.prepared import prep

from ...indoors import shell
from ...mesh import Mesh
from . import buildings, courts, garden, gate, grounds, lake, north, planting, roofs, rooms, slopes, south, stops
from . import kit as K

NAME = "國立清華大學"
POSITION = (24.79455, 120.99455)
VIEW = ((24.794250, 120.995070), (24.793570, 120.995113))  # the square at the northern shore of 成功湖, with a view over the lake to 寄梅亭
FLOODLIGHT = 0.0
SWITCH = 600.0  # each house changes to its simple model by itself, see Mesh.write()
SOURCES = [
    {"source": "Campus of 國立清華大學: outlines of buildings, paths, water, trees and works of art", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/"},
    {"source": "清華校園景點: years, architects, sizes and photographs of some eighty places, read and looked at", "license": "facts only", "credit": "國立清華大學", "url": "https://attractions.site.nthu.edu.tw/"},
    {"source": "Photographs of the campus from 2005 to 2026, looked at for shapes and colours", "license": "see the file pages", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:National_Tsing_Hua_University"},
    {"source": "Aerial photograph 2024, looked at for roofs, plazas and the walk around the lake", "license": "government open data", "credit": "內政部國土測繪中心", "url": "https://maps.nlsc.gov.tw/"},
    {"source": "旺宏館: maps of the storeys, uses and pictures of the rooms, read and looked at", "license": "facts only", "credit": "國立清華大學圖書館", "url": "https://www.lib.nthu.edu.tw/library/libtour.html"},
    {"source": "齋舍介紹: storeys, beds, sizes of the bedrooms, lounges and lifts of the dormitories, read; pictures of 義齋, 清齋 and 鴻齋 looked at", "license": "facts only", "credit": "國立清華大學學生住宿組", "url": "https://sthousing.site.nthu.edu.tw/p/412-1254-3455.php"},
]
OWN = "worldgen:model"
NEEDS = ("indoors",)
FOLDER = Path(__file__).parent
OPEN_AIR = (466.0, 412.0)  # the map calls the red court at 光復路 a building
PLACES = [(240.8, 651.0), (-588.0, -442.0), (-447.7, 171.5), (-386.0, 405.8), (-393.9, -290.4), (-270.1, 206.5)]  # toll houses, pavilions and the tribune, which have no name on the map
GONE = {"研教四區", "研教五區"}  # bare earth on the aerial photograph of 2024
MIDDLE = np.array([-261.29, 138.82])  # centroid of the campus on the map, in campus metres
SMALL = 12.0  # square metres from which on a house has a room to walk into
FEW = 800.0  # square metres that tell the big 小吃部 from the small one


def _campus(features: list[dict]) -> Polygon | None:
    areas = [f for f in features if f["shape"] == "area" and f["tags"].get("name") == NAME and f["kind"] != "building"]
    return max((Polygon(f["points"]).buffer(0) for f in areas), key=lambda p: p.area, default=None)


def _known(name: str, area: float) -> bool:
    return name in GONE or name in buildings.TABLE or name in south.LOOKS or name in north.LOOKS and (name != "小吃部" or area > FEW)


def replaces(feature: dict) -> bool:
    """amend() marks them, because a name such as 工程一館 also fits buildings of other schools."""
    return feature["tags"].get(OWN) == "nthu"


def amend(features: list[dict]) -> None:
    """Mark what has a model here, and give the other houses of the campus storeys and colours."""
    campus = _campus(features)
    if campus is None:
        return
    shift = np.array(campus.centroid.coords[0]) - MIDDLE  # amend() is not told where the scene lies on the earth
    K.redraw(features, shift)
    lake.mark(features, lambda p: np.asarray(p, float) + shift, OWN)
    planting.name_trees(features, shift)
    grounds.ways(features, shift)
    south.ways(features, shift)
    features[:] = [f for f in features if f["tags"].get(K.FLOOR) != NAME]  # amend() may run again
    for module in (gate, garden, grounds, lake, north, south):
        module.floors(lambda shape: K.floor(features, NAME, translate(shape, *shift)))
    inside, modelled = prep(campus.buffer(4)), []
    houses = [(f, Polygon(f["points"], f.get("holes") or ()).buffer(0)) for f in features if f["kind"] in ("building", "building:part") and f["shape"] == "area" and len(f["points"]) > 3]
    houses = [(f, p) for f, p in houses if inside.contains(p.representative_point())]
    for f, p in houses:
        spot = np.array(p.centroid.coords[0]) - shift
        if f["kind"] == "building" and (_known(f["tags"].get("name", ""), p.area) or any(np.hypot(*(spot - q)) < 7 for q in PLACES)):
            f["tags"][OWN] = "nthu"
            if f["tags"].get("name") not in GONE:
                modelled.append(p)
    for f, p in houses:
        tags = f["tags"]
        if replaces(f):
            if buildings.PLAIN in tags:
                modelled.append(p)
            continue
        if any(q.contains(p.representative_point()) or f["kind"] == "building:part" and q.intersects(p) for q in modelled):  # the map's tower of 人文社會館 stands beside the house
            tags[OWN] = "nthu"  # a part of a building that is modelled
        elif f["kind"] == "building" and f["type"] != "roof" and p.area >= SMALL and tags.get("amenity") not in ("bicycle_parking", "shelter") and np.hypot(*(np.array(p.centroid.coords[0]) - shift - OPEN_AIR)) > 9:
            high = buildings.height_of(FOLDER, np.array(p.centroid.coords[0]) - shift)
            tags.setdefault("building:levels", str(buildings.storeys_of(high)) if high else "1" if p.area < 260 else "2")
            tags[OWN], tags[buildings.PLAIN] = "nthu", "yes"
            modelled.append(p)
    for p in modelled:  # no grass and no trees where rooms are
        K.floor(features, NAME, p.buffer(0.3, join_style="mitre"))


def site(frame, ground, features) -> list[dict]:
    m, plain = K.Campus(frame, ground), K.Campus(frame, ground, far=True)
    _houses(plain, features)
    cuts = K.cuts(plain, features)
    if K.lift(plain, features, {"劉炯朗館"}):
        plain = K.Campus(frame, ground, far=True)
        _houses(plain, features)
        cuts = K.cuts(plain, features)
    stands = courts.aside(plain, features, cuts)
    courts.lay(plain, features, "nthu")
    known, exact = lake.site(m, features) + grounds.sites(m) + garden.sites(m), north.sites(plain) + south.sites(plain)
    return known + courts.humps(plain, features, NAME, known + exact) + courts.sites(features, "nthu") + courts.beside(features, cuts) + courts.ramps(features, "nthu") + stands + exact


def trees(frame, features) -> list[dict]:
    m = K.Campus(frame, lambda x, y: 0.0 * x)
    return planting.trees(frame, features) + north.hedges(m) + gate.hedges(m, features)


def _houses(m: K.Campus, features: list[dict]) -> None:
    m.learn_ways(features)
    joined = set()
    for f in features:
        name = f["tags"].get("name", "")
        if f["kind"] != "building" or not replaces(f) or name in GONE or buildings.PLAIN in f["tags"]:
            continue
        shape = m.shape(f)
        special = {**north.LOOKS, **south.LOOKS}.get(name)
        label, kind, own = rooms.use(name, f["tags"])
        if special:
            with m.house(label, shape, kind, **own):
                special(m, shape)
        elif name in buildings.TABLE and name not in joined:
            spec = buildings.TABLE[name]
            if spec.get("wings"):
                joined.add(name)
                shape, spec = buildings.joined([m.shape(q) for q in features if q["kind"] == "building" and q["tags"].get("name") == name and replaces(q)], spec, name)
            with m.house(label, shape, kind, **own):
                buildings.raise_block(m, shape, spec, name)
    with m.house("王默人周安儀文學館", south.LITERATURE, "arts", floors=south.LITERATURE_FLOORS):
        south.literature(m)
    south.arts_college(m)
    buildings.others(m, features, replaces, rooms.plain, FOLDER)
    if not m.far:
        shell.heads(m)  # stairs to the flat roofs
        roofs.furnish(m)


def build(frame, ground, features) -> Mesh:
    m = K.Campus(frame, ground)
    _houses(m, features)
    slopes.lay(m, features)
    lake.build(m, features)
    gate.build(m, features)
    garden.build(m)
    campus = _campus(features)
    grounds.build(m, features, campus)
    if campus is not None:
        stops.build(m, features, campus.contains, m.at, stops.sign, m.campus)
    shell.clear(m)
    return m


def build_far(frame, ground, features) -> Mesh:
    m = K.Campus(frame, ground, far=True)
    _houses(m, features)
    for shape, _, _, name in lake.ponds(m, features):
        K.lid(m, shape.buffer(1.2), lake.surface(m, shape), "water", K.WATER, solid=False)
    return m
