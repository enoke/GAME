"""國立陽明交通大學 光復校區 in Hsinchu: all buildings with their rooms, the lake, the gates and the sports grounds."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from ...indoors import shell
from ...indoors.house import whole
from ...mesh import Mesh
from ..nthu import buildings, courts, roofs, slopes, stops
from ..nthu import kit as K
from ..nthu import lake as waters
from . import auditorium, blocks, electronics, garden, gates, grounds, humanities, library, office, planting, rooms
from . import parts as P
from . import sports

NAME = "國立陽明交通大學"
POSITION = (24.7868, 120.9972)
VIEW = ((24.78735, 120.99945), (24.78885, 121.00045))  # at the southern shore of 竹湖, over the water
FLOODLIGHT = 0.0
SWITCH = 600.0  # each house changes to its simple model by itself, see Mesh.write()
SOURCES = [
    {"source": "Guangfu campus of National Yang Ming Chiao Tung University: outlines, storeys, paths, lake", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/"},
    {"source": "Heights of the houses, and the houses that the map leaves out", "license": "government open data", "credit": "內政部國土測繪中心", "url": "https://maps.nlsc.gov.tw/"},
    {"source": "Aerial photos of the Guangfu campus, looked at for shapes and colours", "license": "see the file pages", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:National_Yang_Ming_Chiao_Tung_University_Guangfu_Campus"},
    {"source": "浩然圖書資訊中心: use of the storeys, read", "license": "facts only", "credit": "館員參訪報告, 東海大學圖書館", "url": "https://dcollection.lib.thu.edu.tw/"},
]
OWN = "worldgen:model"  # marks the map features that a model of this package stands in for
MODELS = {"浩然圖書資訊中心": library.build, "北大門": gates.guard_house, "南大門": gates.guard_house, "綜合球館": sports.arena, "體育館": sports.gymnasium, "司令台": sports.grandstand, "行政大樓": office.build, "中正堂": auditorium.build, "人社一館": humanities.build, "人社二舘": humanities.second, "電子資訊大樓": electronics.build,
          **{name: blocks.builder(name) for name in blocks.TABLE}}
LEVELS = {"浩然圖書資訊中心": library.site, "人社一館": humanities.site, "人社二舘": humanities.second_site, "固態電子系統大樓": blocks.forecourt_site, "學生活動中心": blocks.activity_site}  # who shapes the ground around the house
OPEN = {"司令台"}  # without rooms
FOLDER = Path(__file__).parent
SMALL = 12.0  # square metres from which on a house has a room to walk into
NEEDS = ("indoors", "landmarks/nthu")
SOUTH = ((9.0, -21.0), (22.0, -33.0))  # the name at the south gate, from the middle of the guard house
PLAQUE = ((-28.0, 12.0), (-18.0, 2.0))
NORTH = ((-15.0, -3.5), (-12.0, 1.0), (-9.2, 5.0), (-7.8, 10.0), (-8.8, 17.0), (-12.2, 22.1))  # the wall with the name at the north gate
ISLAND = ((5.3, 7.0), (7.6, 10.1))  # the clipped hedge between its lanes
# Houses with a station of electric kick scooters beside the road before them, see street.py.
STATIONS = ("工程三館", "工程四館", "科學一館", "科學三館", "綜合一館", "中正堂", "第二餐廳")
STATION = "worldgen:station"
GROVE = "worldgen:grove"  # marks what photographs show and the map does not: the 黑板樹 before 工程六館, bushes, a pavement
PONDS = {"荷花池": (-0.3, 6.0, None)}  # small waters that the terrain data does not show, see nthu/lake.py
PAVILIONS = {"振吾亭": 5.0, "樹下涼亭": 4.0}  # width in metres, estimated


def replaces(feature: dict) -> bool:
    """amend() marks them, because a name alone also fits buildings of other schools."""
    return feature.get("tags", {}).get(OWN) == "nycu"


def amend(features: list[dict]) -> None:
    features[:] = [f for f in features if f["tags"].get(K.FLOOR) != NAME]  # amend() may run again
    features[:] = [f for f in features if STATION not in f["tags"] and GROVE not in f["tags"]]
    K.redraw(features)
    grounds.pave(features)
    planting.mark(features)
    houses = [(f, P.area(f)) for f in P.on_campus(features) if f["kind"] in ("building", "building:part") and f["shape"] == "area"]
    modelled = [shape for f, shape in houses if f["kind"] == "building" and f["tags"].get("name") in MODELS]
    for f, shape in houses:
        tags = f["tags"]
        if f["kind"] == "building" and tags.get("name") in MODELS:
            tags[OWN] = "nycu"
        elif any(q.contains(shape.representative_point()) or f["kind"] == "building:part" and q.intersects(shape) for q in modelled):
            tags[OWN] = "nycu"  # a part of a building that is modelled
        elif f["kind"] == "building" and f["type"] != "roof" and shape.area >= SMALL and tags.get("amenity") not in ("bicycle_parking", "shelter"):
            tags[OWN], tags[buildings.PLAIN] = "nycu", "yes"
            modelled.append(shape)
    for f, shape in houses:
        if f["kind"] == "building" and f["tags"].get("name") == "體育館":
            side = max(P.faces(shape), key=lambda face: face.n[1])
            modelled.append(P.Polygon(side.ring(-4.0, side.length + 4.0, 0.0, sports.FORECOURT)))
        elif f["kind"] == "building" and f["tags"].get("name") == "第二餐廳" and (deck := blocks.terrace(shape)) is not None:
            modelled.append(P.Polygon(deck))
        elif f["kind"] == "building" and f["tags"].get("name") == "資訊技術服務中心" and (court := blocks.terrace(shape)) is not None:
            modelled.append(P.Polygon(court))
        elif f["kind"] == "building" and f["tags"].get("name") == "固態電子系統大樓":
            steps, pavement = blocks.forecourt(shape)
            modelled.append(steps)
            features.append({"kind": "highway", "type": "pedestrian", "shape": "area", "points": [list(p) for p in pavement.exterior.coords], "holes": [], "tags": {"area": "yes", "worldgen:laid": "pale slabs", GROVE: "nycu"}})
        elif f["kind"] == "building" and f["tags"].get("name") == "人社一館":
            modelled.append(humanities.COURT)
        elif f["kind"] == "building" and f["tags"].get("name") == "人社二舘":
            modelled.append(humanities.PAVED)
            features += humanities.plants(GROVE)
    for f, *_ in _decks(features):
        f["tags"][OWN] = "nycu"
    for shape in modelled:  # no grass and no trees where rooms are
        K.floor(features, NAME, shape.buffer(0.3, join_style="mitre"))
    roads = stops.Roads(features)
    for f, shape in houses:
        if f["kind"] == "building" and f["tags"].get("name") in STATIONS and (found := roads.edge(shape.centroid.coords[0], 1.7, 90.0)) is not None:
            features.append({"kind": "amenity", "type": "kick-scooter_rental", "shape": "point", "points": [found[0].tolist()], "holes": [], "tags": {"amenity": "kick-scooter_rental", STATION: "nycu"}})
    features.append({"kind": "natural", "type": "grove", "shape": "area", "points": [[100.0, -453.0], [128.0, -453.0], [128.0, -471.0], [100.0, -471.0], [100.0, -453.0]], "holes": [], "tags": {"species": "Alstonia scholaris", "height": "11", GROVE: "nycu"}})


def site(frame, ground, features) -> list[dict]:
    plain = K.Campus(frame, ground, far=True)
    _houses(plain, features)
    cuts = K.cuts(plain, features)
    if K.lift(plain, features, LEVELS):
        plain = K.Campus(frame, ground, far=True)
        _houses(plain, features)
        cuts = K.cuts(plain, features)
    stands = courts.aside(plain, features, cuts)
    courts.lay(plain, features, "nycu")
    levels = [place for f in features if f["kind"] == "building" and replaces(f) and (level := LEVELS.get(f["tags"].get("name"))) for place in level(plain, whole(plain.shape(f))[0])]
    known, exact = grounds.site(features, ground) + waters.site(plain, features, PONDS), [{**place, "ring": plain.scene(place["ring"]).tolist()} for place in levels]
    return known + courts.humps(plain, features, NAME, known + exact) + courts.sites(features, "nycu") + courts.beside(features, cuts) + courts.ramps(features, "nycu") + stands + exact


def _houses(m: K.Campus, features: list[dict]) -> None:
    m.learn_ways(features)
    drawn = [blocks.GLASS_STAIR]
    for f in features:
        name = f["tags"].get("name", "")
        if f["kind"] != "building" or not replaces(f) or name not in MODELS:
            continue
        shape = whole(m.shape(f))[0]
        if MODELS[name] is library.build:
            drawn.append(library.canopy(m, shape))
        if name in OPEN:
            MODELS[name](m, shape, m.at)
            continue
        label, kind, own = rooms.use(name)
        with m.house(label, shape, kind, **own):
            MODELS[name](m, shape, m.at)
    buildings.others(m, features, replaces, rooms.plain, FOLDER, drawn=drawn)
    if not m.far:
        shell.heads(m)  # stairs to the flat roofs
        roofs.furnish(m)


def _water(features: list[dict], name: str):
    return next((P.area(f) for f in features if f["type"] == "water" and f["shape"] == "area" and f["tags"].get("name") == name), None)


def _gate_walls(m: Mesh, features: list[dict], ground) -> None:
    """The walls stand beside the lanes, so their place follows from the guard houses."""
    for f in P.on_campus(features):
        if f["kind"] != "building" or f["tags"].get("name") not in ("北大門", "南大門"):
            continue
        x, y = P.area(f).centroid.coords[0]
        if f["tags"]["name"] == "北大門":  # after the aerial photograph: west of the lanes, bending from 大學路 into the campus
            gates.name_wall(m, [(x + dx, y + dy) for dx, dy in NORTH], ground, (1.2, 3.5), middle=0.78, width=9.5, kerb=1.5)
        else:
            gates.monument(m, *[(x + dx, y + dy) for dx, dy in SOUTH], ground)
            gates.plaque(m, *[(x + dx, y + dy) for dx, dy in PLAQUE], ground)


def _lake(m: Mesh, features: list[dict], ground) -> None:
    lake = _water(features, "竹湖")
    if lake is None:
        return
    water = float(np.min(ground(*np.asarray(lake.buffer(1.0).exterior.coords)[:, :2].T)))
    docks = [P.area(f) for f in P.on_campus(features) if f["type"] == "quay" and f["shape"] == "area"]
    for shape in docks:
        garden.dock(m, shape, water)
    garden.shore(m, lake, ground, water, [d.buffer(2.5) for d in docks])
    for f in features:
        if f["type"] == "fountain" and f["shape"] == "point" and lake.contains(Point(f["points"][0])):
            garden.jet(m, *f["points"][0], water)
    west, south, east, north = lake.bounds
    spot = lake.buffer(-14).exterior.interpolate(0.6, normalized=True)
    garden.goose_hut(m, spot.x, spot.y, water)
    bank = lake.buffer(3.2).exterior
    start = bank.project(Point(west + 0.30 * (east - west), north))
    garden.columns(m, bank.interpolate(start).coords[0], bank.interpolate(start + 14).coords[0], ground)


def _decks(features: list[dict]):
    """The walks of wood over 荷花池: each with the outline of the water and its line, from the bank."""
    pond = _water(features, "荷花池")
    for f in P.on_campus(features) if pond is not None else ():
        if f["kind"] == "highway" and f["shape"] == "line" and f["tags"].get("bridge") == "yes" and (line := LineString(f["points"])).intersects(pond):
            yield f, pond, line if not pond.contains(Point(line.coords[0])) else line.reverse()


def _pond(m: Mesh, features: list[dict], ground) -> None:
    """荷花池 has thick round posts of granite with a groove below their heads, and a chain of steel."""
    pond = _water(features, "荷花池")
    if pond is None:
        return
    water = float(np.median(ground(*np.asarray(pond.buffer(1.5).exterior.segmentize(3).coords)[:, :2].T))) - 0.3  # as waters.surface()
    for _, _, line in _decks(features):
        garden.lotus_deck(m, line.coords, water, ground)
    paths = [LineString(f["points"]).buffer(1.4) for f in P.on_campus(features) if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    garden.shore(m, pond, ground, water, paths, P.STEEL, ((0.19, 0), (0.19, 1.40), (0.175, 1.41), (0.175, 1.44), (0.19, 1.45), (0.19, 1.57), (0.16, 1.61), (0.0, 1.62)))


def trees(frame, features) -> list[dict]:
    """Bald cypresses along 落羽松步道, bamboo in 百竹園, pines on 松林立翠. The map of the leaves knows the trees along the roads."""
    turn, result = np.random.default_rng(7), []
    built = [P.area(f).buffer(3.0) for f in P.on_campus(features) if f["kind"] == "building" and f["shape"] == "area"]
    tree = STRtree(built) if built else None

    def add(species, x, y, low, high):
        if tree is None or not len(tree.query(Point(x, y), predicate="intersects")):
            result.append({"species": species, "x": float(x), "y": float(y), "height": float(turn.uniform(low, high))})

    def avenue(points, species, out, step, low, high):
        line = LineString(points)
        for s in np.arange(step / 2, line.length, step):
            a, b = (np.array(line.interpolate(v).coords[0]) for v in (max(s - 1, 0), min(s + 1, line.length)))
            n = np.array([a[1] - b[1], b[0] - a[0]]) / max(np.linalg.norm(b - a), 1e-6)
            for side in (-1, 1):
                add(species, *((a + b) / 2 + n * side * out), low, high)

    for f in P.on_campus(features):
        name = f["tags"].get("name", "")
        if f["kind"] == "building" and name == "體育館":
            side = max(P.faces(P.area(f)), key=lambda face: face.n[1])
            for s in (9.0, side.length - 5.0):
                x, y = side.at(s, sports.FORECOURT - 3.4)
                result.append({"species": "juniper", "x": float(x), "y": float(y), "height": 3.6})
        if f["kind"] == "building" and name == "南大門":  # a low hedge before the name, a high one behind it
            middle = np.array(P.area(f).centroid.coords[0])
            for (a, b), out, high in ((SOUTH, 1.3, 0.75), (SOUTH, -1.6, 2.0), (PLAQUE, 1.2, 0.75)):
                face = P.Face(middle + a, middle + b)
                for s in np.arange(0.5, face.length, 1.0):
                    x, y = face.at(s, out)
                    result.append({"species": "hedge", "x": float(x), "y": float(y), "height": high, "turn": float(np.arctan2(face.u[1], face.u[0]))})
        if f["kind"] == "building" and name == "北大門":
            result += gates.hedges(np.array(P.area(f).centroid.coords[0]) + NORTH, np.array(P.area(f).centroid.coords[0]) + ISLAND, turn)
        if f["kind"] == "building" and name == "中正堂":
            result += auditorium.hedges()
        if f["kind"] == "building" and name.startswith("資訊技術服務中心"):  # they root in the ground below the box and look over its edge
            face, start, end = blocks.planter(P.area(f))
            result += [{"species": "hedge", "x": float(x), "y": float(y), "height": 1.15, "turn": float(np.arctan2(face.u[1], face.u[0]))} for x, y in (face.at(s, -0.57) for s in np.arange(start + 0.6, end - 0.3, 0.9))]
        if f["shape"] == "line" and len(f["points"]) > 1:
            if name == "交大落羽松步道":
                avenue(f["points"], "bald_cypress", 3.5, 5.0, 9, 14)
        elif name == "松林立翠" and f["shape"] == "area":
            grove = P.area(f).buffer(-1.0)
            west, south, east, north = grove.bounds
            for x in np.arange(west, east, 4.5):
                for y in np.arange(south, north, 4.5):
                    p = Point(x + turn.uniform(-1.2, 1.2), y + turn.uniform(-1.2, 1.2))
                    if grove.contains(p):
                        add("pine", p.x, p.y, 13, 17)
        elif name == "百竹園" and f["shape"] == "area":
            garden_shape, paths = P.area(f), [LineString(q["points"]).buffer(2.0) for q in features if q["kind"] == "highway" and q["shape"] == "line" and len(q["points"]) > 1]
            west, south, east, north = garden_shape.bounds
            keep = garden_shape.buffer(-2.0).difference(unary_union([q for q in paths if q.intersects(garden_shape)]))
            for x in np.arange(west, east, 5.5):
                for y in np.arange(south, north, 5.5):
                    p = Point(x + turn.uniform(-1.8, 1.8), y + turn.uniform(-1.8, 1.8))
                    if keep.contains(p):
                        add("bamboo", p.x, p.y, 6, 11)
    return result + planting.trees(features)


def _open_air(m: Mesh, features: list[dict], ground) -> None:
    for i, f in enumerate(P.on_campus(features)):
        name = f["tags"].get("name", "")
        x, y = np.mean(np.reshape(f["points"], (-1, 2)), 0)
        if f["type"] == "shelter" and name in PAVILIONS:
            garden.pavilion(m, x, y, ground, PAVILIONS[name])
        elif f["type"] == "shelter" and name == "九思亭":
            garden.nine_thoughts(m, x, y, ground)
        elif f["type"] == "artwork" and f["shape"] == "point" and name != "飲水思源":
            garden.marker_stone(m, x, y, ground, i)
    grounds.build(m, features, ground)
    outline = P.campus(features)
    if outline is not None:
        stops.build(m, features, outline.contains, ground, stops.pylon)
    _gate_walls(m, features, ground)
    _lake(m, features, ground)
    _pond(m, features, ground)


def _whole(frame, ground, features, far: bool) -> K.Campus:
    m, around = K.Campus(frame, ground, far), Mesh()  # the houses are given in campus metres, what lies around them in metres of the scene
    _houses(m, features)
    slopes.lay(m, features)
    for shape, _, _, name in waters.ponds(m, features, PONDS):
        if far:
            K.lid(m, shape.buffer(1.2), waters.surface(m, shape), "water", K.WATER, solid=False)
        else:
            waters.pond(m, shape, waters.surface(m, shape), name, features)
    _open_air(around, features, ground)
    for key, parts in around.groups.items():
        m.groups.setdefault(key, []).extend(parts)
    if not far:
        shell.clear(m)
    return m


def build(frame, ground, features) -> Mesh:
    return _whole(frame, ground, features, False)


def build_far(frame, ground, features) -> Mesh:
    return _whole(frame, ground, features, True)
