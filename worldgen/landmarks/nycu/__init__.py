"""國立陽明交通大學 光復校區 in Hsinchu: the buildings that people know as own models, the others through better map tags."""

from __future__ import annotations

import numpy as np
from shapely import STRtree
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from ...mesh import Mesh
from . import blocks, garden, gates, grounds, library, office
from . import parts as P
from . import sports

NAME = "國立陽明交通大學"
POSITION = (24.7868, 120.9972)
VIEW = ((24.78735, 120.99945), (24.78885, 121.00045))  # at the southern shore of 竹湖, over the water
FLOODLIGHT = 0.15
SOURCES = [
    {"source": "Guangfu campus of National Yang Ming Chiao Tung University: outlines, storeys, paths, lake", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/"},
    {"source": "Aerial photos of the Guangfu campus, looked at for shapes and colours", "license": "see the file pages", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:National_Yang_Ming_Chiao_Tung_University_Guangfu_Campus"},
]
OWN = "worldgen:model"  # marks the map features that a model of this package stands in for
MODELS = {"浩然圖書資訊中心": library.build, "北大門": gates.guard_house, "南大門": gates.guard_house, "綜合球館": sports.arena, "體育館": sports.gymnasium, "司令台": sports.grandstand, "行政大樓": office.build,
          **{name: blocks.builder(name) for name in blocks.LOOKS}}
PAVILIONS = {"九思亭": 6.0, "振吾亭": 5.0, "樹下涼亭": 4.0}  # width in metres, estimated
# Colours read from aerial photos: the shade in the sun, not a measured paint.
COLOURS = {"科學一館": "#cfcabd", "工程一館": "#d0cabb", "工程二館": "#d0cabb", "資訊技術服務中心": "#d6d2c6", "人社一館": "#d8d3c5",
           "游泳館": "#e6e7e4", "中正堂": "#d8d6cc", "學生活動中心": "#cbc4b2",
           "管理一館": "#a8a197", "第二餐廳": "#a5a8aa", "羽球館": "#d8d6cf", "人社二舘": "#d0cbbd", }
# Storeys that the map leaves out, estimated from photos.
LEVELS = {"奈米電子研究大樓": "5", "小木屋鬆餅": "1", "24k": "1"}


def replaces(feature: dict) -> bool:
    """amend() marks them, because a name alone also fits buildings of other schools."""
    return feature.get("tags", {}).get(OWN) == "nycu"


def amend(features: list[dict]) -> None:
    grounds.pave(features)
    for f in P.on_campus(features):
        if f["kind"] != "building" or f["shape"] != "area":
            continue
        name, tags = f["tags"].get("name", ""), f["tags"]
        if name in MODELS:
            tags[OWN] = "nycu"
        if name in COLOURS:
            tags["building:colour"] = COLOURS[name]
            tags.setdefault("roof:shape", "flat")
        if name in LEVELS and not str(tags.get("building:levels", "")).isdigit():
            tags["building:levels"] = LEVELS[name]


def site(frame, ground, features) -> list[dict]:
    return grounds.site(features, ground)


def _water(features: list[dict], name: str):
    return next((P.area(f) for f in features if f["type"] == "water" and f["shape"] == "area" and f["tags"].get("name") == name), None)


def _gate_walls(m: Mesh, features: list[dict], ground) -> None:
    """The walls stand beside the lanes, so their place follows from the guard houses. Lengths estimated from photos."""
    for f in P.on_campus(features):
        if f["kind"] != "building" or f["tags"].get("name") not in ("北大門", "南大門"):
            continue
        x, y = P.area(f).centroid.coords[0]
        if f["tags"]["name"] == "北大門":  # west of the lanes, bending from 大學路 into the campus
            gates.name_wall(m, [(x + dx, y + dy) for dx, dy in ((-33, 27), (-26, 23.5), (-20, 19), (-15.5, 13), (-13.5, 6), (-13.5, -1))][::-1], ground, 1.9)
        else:
            gates.name_wall(m, [(x + dx, y + dy) for dx, dy in ((9, -21), (22, -33))], ground, 1.3, english="")
            gates.name_wall(m, [(x + dx, y + dy) for dx, dy in ((-28, 12), (-18, 2))], ground, 1.3, name="")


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
    bank = lake.buffer(3.2).exterior
    start = bank.project(Point(west + 0.30 * (east - west), north))
    garden.columns(m, bank.interpolate(start).coords[0], bank.interpolate(start + 14).coords[0], ground)


def trees(frame, features) -> list[dict]:
    """Bald cypresses along 落羽松步道, bamboo in 百竹園, avenues along 環校道路 and 率意通衢."""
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
        if f["shape"] == "line" and len(f["points"]) > 1:
            if name == "交大落羽松步道":
                avenue(f["points"], "bald_cypress", 3.5, 5.0, 9, 14)
            elif name == "環校道路":
                avenue(f["points"], "broadleaf", 6.5, 11.0, 8, 12)
            elif name == "率意通衢":
                avenue(f["points"], "broadleaf", 6.0, 9.0, 9, 13)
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
    return result


def build(frame, ground, features) -> Mesh:
    m = Mesh()
    for f in features:
        if replaces(f) and f["tags"].get("name") in MODELS:
            MODELS[f["tags"]["name"]](m, P.area(f), ground)
    for i, f in enumerate(P.on_campus(features)):
        name = f["tags"].get("name", "")
        x, y = np.mean(np.reshape(f["points"], (-1, 2)), 0)
        if f["type"] == "shelter" and name in PAVILIONS:
            garden.pavilion(m, x, y, ground, PAVILIONS[name])
        elif f["type"] == "artwork" and f["shape"] == "point" and name != "飲水思源":
            garden.marker_stone(m, x, y, ground, i)
    grounds.build(m, features, ground)
    _gate_walls(m, features, ground)
    _lake(m, features, ground)
    return m
