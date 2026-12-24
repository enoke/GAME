"""國立清華大學 in Hsinchu: gate, lake, lawn, institutes, dormitories, gardens and works of art, as they stood in 2026."""

from __future__ import annotations

import numpy as np
from shapely.affinity import translate
from shapely.geometry import Polygon
from shapely.prepared import prep

from ...mesh import Mesh
from . import buildings, garden, gate, grounds, lake, north, planting, rooms, south
from . import kit as K

NAME = "國立清華大學"
POSITION = (24.79455, 120.99455)
VIEW = ((24.794250, 120.995070), (24.793570, 120.995113))  # the square at the northern shore of 成功湖, with a view over the lake to 寄梅亭
FLOODLIGHT = 0.12
SWITCH = 1600.0  # measured from the middle, so the whole campus has its detailed models
SOURCES = [
    {"source": "Campus of 國立清華大學: outlines of buildings, paths, water, trees and works of art", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/"},
    {"source": "清華校園景點: years, architects, sizes and photographs of some eighty places, read and looked at", "license": "facts only", "credit": "國立清華大學", "url": "https://attractions.site.nthu.edu.tw/"},
    {"source": "Photographs of the campus from 2005 to 2026, looked at for shapes and colours", "license": "see the file pages", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:National_Tsing_Hua_University"},
    {"source": "Aerial photograph 2024, looked at for roofs, plazas and the walk around the lake", "license": "government open data", "credit": "內政部國土測繪中心", "url": "https://maps.nlsc.gov.tw/"},
]
OWN = "worldgen:model"
PLACES = [(240.8, 651.0), (-588.0, -442.0), (-447.7, 171.5), (-386.0, 405.8), (-393.9, -290.4), (-270.1, 206.5)]  # toll houses, pavilions and the tribune, which have no name on the map
GONE = {"研教四區", "研教五區"}  # bare earth on the aerial photograph of 2024
MIDDLE = np.array([-261.29, 138.82])  # centroid of the campus on the map, in campus metres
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
    lake.mark(features, lambda p: np.asarray(p, float) + shift, OWN)
    features[:] = [f for f in features if f["tags"].get(K.FLOOR) != NAME]  # amend() may run again
    for module in (gate, garden, grounds, lake):
        module.floors(lambda shape: K.floor(features, NAME, translate(shape, *shift)))
    planting.name_trees(features, shift)
    inside, modelled = prep(campus.buffer(4)), []
    houses = [(f, Polygon(f["points"]).buffer(0)) for f in features if f["kind"] in ("building", "building:part") and f["shape"] == "area" and len(f["points"]) > 3]
    houses = [(f, p) for f, p in houses if inside.contains(p.representative_point())]
    for f, p in houses:
        spot = np.array(p.centroid.coords[0]) - shift
        if f["kind"] == "building" and (_known(f["tags"].get("name", ""), p.area) or any(np.hypot(*(spot - q)) < 7 for q in PLACES)):
            f["tags"][OWN] = "nthu"
            modelled.append(p)
    for f, p in houses:
        tags = f["tags"]
        if replaces(f):
            continue
        if any(q.contains(p.representative_point()) for q in modelled):
            tags[OWN] = "nthu"  # a part of a building that is modelled
        elif f["type"] not in ("roof", "hut", "toilets") and tags.get("amenity") not in ("bicycle_parking", "shelter"):
            tags.setdefault("building:levels", "1" if p.area < 60 else "4" if p.area > 250 else "3")
            tags.setdefault("building:colour", "#cfcac0" if p.area > 250 else "#b9a596")
            tags.setdefault("roof:shape", "flat")


def site(frame, ground, features) -> list[dict]:
    m, plain = K.Campus(frame, ground), K.Campus(frame, ground, far=True)
    _houses(plain, features)
    return lake.site(m, features) + grounds.sites(m) + garden.sites(m) + K.cuts(plain)


def trees(frame, features) -> list[dict]:
    return planting.trees(frame, features)


def _houses(m: K.Campus, features: list[dict]) -> None:
    for f in features:
        name = f["tags"].get("name", "")
        if f["kind"] != "building" or not replaces(f) or name in GONE:
            continue
        shape = m.shape(f)
        special = {**north.LOOKS, **south.LOOKS}.get(name)
        label, kind, own = rooms.use(name, f["tags"])
        if special:
            with m.house(label, shape, kind, **own):
                special(m, shape)
        elif name in buildings.TABLE:
            with m.house(label, shape, kind, **own):
                buildings.raise_block(m, shape, buildings.TABLE[name], name)
    for make in south.UNMAPPED:
        make(m)


def build(frame, ground, features) -> Mesh:
    m = K.Campus(frame, ground)
    _houses(m, features)
    lake.build(m, features)
    gate.build(m, features)
    garden.build(m)
    grounds.build(m, features, _campus(features))
    return m


def build_far(frame, ground, features) -> Mesh:
    m = K.Campus(frame, ground, far=True)
    _houses(m, features)
    for shape, _, _, name in lake.ponds(m, features):
        K.lid(m, shape.buffer(1.2), lake.surface(m, shape), "glass", K.WATER, solid=False)
    return m
