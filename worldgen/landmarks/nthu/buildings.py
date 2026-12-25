"""The ordinary buildings of the campus: outline from the map, storeys and look from photographs.

Storeys, floor heights and colours are read from photographs unless the map gives them. What has a shape of its own
is in north.py and south.py. The small houses without a name take their height from the national 3D map; those that
only this survey shows are kept in surveyed.json, without the ones that are gone on the aerial photograph of 2024.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from shapely import STRtree, union_all
from shapely.geometry import Point, Polygon

from ...compose.buildings import number
from . import kit as K

GRID = dict(wall=K.WHITE, bay=3.1, pier=1.15, sill=1.15, head=0.75, depth=0.5)
RIBBON = dict(wall=K.WHITE, bay=7.2, pier=0.55, sill=1.05, head=0.6, depth=0.35)
WARD = dict(surface="tiles", bay=3.4, pier=1.1, sill=1.0, head=0.7, depth=0.35, parapet=1.1, split=2, units=0.13, glass=K.FRAME_GREY)
OLD_WHITE, WARM, SAND, ASH = (0.50, 0.49, 0.45), (0.46, 0.41, 0.34), (0.40, 0.33, 0.25), (0.24, 0.235, 0.225)
GREEN_ROOF, SHEET, RED_ROOF = (0.085, 0.115, 0.050), (0.42, 0.42, 0.41), (0.26, 0.085, 0.055)

# name: storeys, metres per storey, look; door: a point in front of the entrance; letters: words beside it; up: the storey it leads to; porch: other options of its entrance.
TABLE: dict[str, dict] = {
    "第一綜合大樓: 行政大樓": dict(storeys=3, sh=3.7, look=dict(RIBBON, surface="mosaic", bay=5.4, split=3, mullion=0.12, sill=1.2, head=0.9, units=0.07), door=(14, 455), wide=7.0),
    "第四綜合大樓": dict(storeys=2, sh=3.8, look=dict(wall=OLD_WHITE, surface="mosaic", bay=4.0, split=2, pier=0.5, sill=1.1, head=0.7, depth=0.55, band=K.CREAM, units=0.12), door=(192, 566), wide=6.0),
    "創新育成中心": dict(storeys=2, sh=3.6, look=dict(RIBBON, wall=WARM), roof=(0.42, 0.38, 0.27), door=(188, 520)),
    "科儀中心": dict(storeys=2, sh=3.9, look=dict(WARD, wall=(0.27, 0.095, 0.062), bay=5.5, pier=2.6, depth=0.3, units=0.12), roof=K.TERRACOTTA, door=(158, 425)),
    "工程三館": dict(storeys=6, sh=3.6, look=dict(RIBBON, surface="mosaic", bay=4.2, split=2, pier=0.9, units=0.13), roof=SHEET, door=(-195, 630)),
    "材料科技館: 工程四館": dict(storeys=4, sh=3.8, look=dict(wall=(0.50, 0.49, 0.45), bay=3.7, split=2, mullion=0.24, pier=0.62, sill=1.15, head=0.75, depth=0.4, fins=0.42, fin_wide=0.5, units=0.21), door=(-275, 636), wide=10.0, deep=4.0,
                         porch=dict(sign="材料系", ink=(0.10, 0.17, 0.34), fascia=0.95, colour=(0.33, 0.34, 0.36), surface="painted_metal")),
    "材料實驗館": dict(storeys=5, sh=3.0, look=dict(RIBBON, bay=3.7, split=2, pier=0.7, fins=0.35, units=0.17), roof=SHEET, door=(-350, 670)),
    "合金實驗館": dict(storeys=1, sh=5.0, look=dict(wall=(0.36, 0.38, 0.38), surface="painted_metal", bay=6.0, pier=2.2, sill=2.6, head=0.8, pipes=False), roof=(0.20, 0.20, 0.20), door=(-440, 697)),
    "動機化學實驗室": dict(storeys=2, sh=3.4, look=dict(RIBBON, wall=OLD_WHITE, bay=5.0, split=2, pier=1.0, units=0.13), roof=(0.30, 0.29, 0.28), door=(75, 670)),
    "醫輔中心": dict(storeys=2, sh=3.6, look=dict(wall=(0.45, 0.27, 0.215), surface="tiles", band=K.WHITE, pier_colour=(0.45, 0.27, 0.215), bay=4.6, pier=2.9, sill=1.0, head=0.7, depth=0.25, units=0.21), door=(12, 622), wide=3.0, deep=2.2,
                 porch=dict(gable=1.1, sign="", colour=K.PALE, surface="concrete", stone=None)),
    "加速器館": dict(storeys=2, sh=4.2, look=dict(RIBBON, bay=6.0, split=2, pier=2.2, sill=1.6, units=0.12), roof=SHEET, door=(-212, -190)),
    "高能光電實驗室": dict(storeys=3, sh=4.4, look=dict(RIBBON, surface="mosaic", bay=6.0, split=2, pier=2.0, sill=1.6), door=(-277, -215)),
    "生醫工程與環境科學館": dict(storeys=4, sh=3.7, look=dict(RIBBON, surface="mosaic", bay=4.4, split=2, pier=0.9, units=0.15), door=(-325, -132)),
    "同位素館": dict(storeys=2, sh=4.2, look=dict(GRID, surface="mosaic", bay=4.4, pier=2.0, sill=2.0, head=0.6), door=(-233, -160), wide=8.0, deep=4.0, letters=("原科中心同位素館", 0.42)),
    "社團辦公室": dict(storeys=2, sh=3.0, look=dict(RIBBON, wall=OLD_WHITE, bay=4.2, split=2, pier=0.8, units=0.17), door=(-3, 300)),
    "莊敬樓": dict(storeys=4, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "自強樓": dict(storeys=4, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "駐衛警察隊": dict(storeys=2, sh=3.3, look=dict(WARD, wall=(0.30, 0.078, 0.045), bay=4.2, pier=1.4, units=0.13), door=(-260, 122), wide=2.6, porch=dict(sign="駐衛警察隊", ink=K.GOLD)),
    "電工房": dict(storeys=2, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "藝術工坊": dict(storeys=1, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "陶藝教室": dict(storeys=1, sh=3.2, look=dict(WARD, wall=OLD_WHITE)),
    "清齋": dict(storeys=10, counted=True, sh=3.3, look=dict(WARD, wall=K.WHITE, bay=3.0, pier=1.2, sill=1.05, head=0.6), roof=(0.33, 0.27, 0.23), door=(-104, 74), wide=7.0, deep=4.0),
    "儒齋": dict(storeys=7, counted=True, sh=3.2, look=dict(WARD, wall=(0.40, 0.385, 0.36)), door=(6, 26), wide=5.0),
    "學齋": dict(storeys=7, counted=True, sh=3.2, look=dict(WARD, wall=(0.42, 0.39, 0.35)), door=(-108, -48), wide=5.0),
    "鴻齋": dict(storeys=9, sh=3.2, look=dict(WARD, wall=(0.42, 0.36, 0.32)), door=(-50, 24), wide=3.0, wings=True),
    "碩齋": dict(storeys=5, counted=True, sh=3.2, look=dict(WARD, wall=K.WHITE), door=(230, 95), wide=5.0),
    "新齋": dict(storeys=8, counted=True, sh=3.3, look=dict(WARD, wall=(0.32, 0.155, 0.11)), door=(-155, 112), wide=5.0),
    "仁齋": dict(storeys=4, counted=True, sh=3.2, look=dict(WARD, wall=(0.40, 0.31, 0.24), bay=3.0), door=(150, 116), wide=4.0),
    "實齋": dict(storeys=5, counted=True, sh=3.2, look=dict(WARD, wall=(0.40, 0.31, 0.24), bay=3.0), door=(70, 118), wide=4.0),
    "實齋交誼廳": dict(storeys=2, sh=3.4, look=dict(WARD, wall=OLD_WHITE, bay=4.0, pier=0.8), door=(18, 104), wide=4.0),
    "信齋A": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(135, 60), wide=3.4),
    "信齋B": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(135, 50), wide=3.4),
    "信齋C": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(82, 46), wide=3.4),
    "禮齋": dict(storeys=4, counted=True, sh=3.2, look=dict(WARD, wall=(0.44, 0.40, 0.34)), door=(92, 84), wide=3.4),
    "義齋": dict(storeys=4, counted=True, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-82, 56), wide=3.4),
    "誠齋": dict(storeys=3, counted=True, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-78, 94), wide=3.4),
    "華齋": dict(storeys=3, counted=True, sh=3.2, look=dict(WARD, wall=(0.44, 0.41, 0.36)), door=(-33, 122), wide=3.4),
    "善齋": dict(storeys=3, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-80, 170), wide=3.0),
    "明齋": dict(storeys=3, counted=True, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-100, 244), wide=3.4),
    "平齋": dict(storeys=3, counted=True, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-96, 226), wide=3.4, bridge=(-152.42, 223.0)),
    "雅齋": dict(storeys=6, sh=3.2, look=dict(WARD, wall=(0.32, 0.155, 0.11)), door=(-262, 220), wide=4.0),
    "靜齋": dict(storeys=4, counted=True, sunk=2.3, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-300, 236), wide=4.0),
    "慧齋": dict(storeys=2, counted=True, sh=3.2, look=dict(WARD, wall=OLD_WHITE), door=(-300, 150), wide=4.0),
    "文齋": dict(storeys=5, counted=True, sh=3.2, look=dict(WARD, wall=(0.44, 0.42, 0.38)), door=(-350, 170), wide=4.0),
}


PLAIN = "worldgen:plain"  # marks the houses that ordinary() dresses


@lru_cache(4)
def surveyed(folder: Path) -> dict:
    return json.loads((folder / "surveyed.json").read_text("utf-8"))


def storeys_of(height: float) -> int:
    return max(1, round((height - 0.7) / 3.2))


def height_of(folder: Path, spot) -> float | None:
    """Height that the survey gives for the house around a place in campus metres."""
    known = np.array(surveyed(folder)["heights"])
    away = np.hypot(*(known[:, :2] - spot).T)
    return float(known[away.argmin(), 2]) if away.min() < 6 else None


def ordinary(shape: Polygon, height: float, walls: str = "R") -> dict:
    """Storeys and look of a house that nobody has described. walls is the code of the topographic map: R concrete, B brick, M sheet metal."""
    x, y = shape.centroid.coords[0]
    dice = np.random.default_rng([int(abs(x) * 10), int(abs(y) * 10)])
    pick = lambda options: options[int(dice.integers(len(options)))]
    levels = storeys_of(height)
    small = dict(corner=0.5, bay=2.7) if shape.area < 60 else {}
    if walls in "MT":
        look = dict(wall=pick([(0.36, 0.38, 0.38), (0.20, 0.29, 0.26), (0.42, 0.42, 0.40)]), surface="painted_metal", bay=5.0, pier=2.6, sill=1.3, head=0.9, depth=0.15, parapet=0.15)
        roof = pick([SHEET, (0.10, 0.17, 0.14), (0.20, 0.20, 0.20)])
    elif walls == "B" and levels == 1:
        look, roof = dict(WARD, wall=pick([K.BRICK, OLD_WHITE, (0.40, 0.31, 0.24)]), bay=3.2, parapet=0.3, split=1), pick([RED_ROOF, (0.16, 0.155, 0.15)])
        look["surface"] = "brick" if look["wall"] == K.BRICK else "plaster"
    elif shape.area > 450:
        look, roof = dict(RIBBON, wall=pick([OLD_WHITE, WARM, K.WHITE]), surface=pick(["plaster", "mosaic", "tiles"]), bay=4.6, split=2, pier=0.9, units=0.15), K.ROOF
    else:
        look, roof = dict(WARD, wall=pick([OLD_WHITE, (0.44, 0.40, 0.34), (0.40, 0.31, 0.24), WARM, K.WHITE]), surface=pick(["plaster", "mosaic", "tiles"]), bay=3.0 if shape.area < 160 else 3.4, split=1 if shape.area < 160 else 2), pick([K.ROOF, (0.30, 0.29, 0.28), (0.33, 0.27, 0.23)])
    return dict(storeys=levels, sh=float(np.clip((height - 0.7) / levels, 2.9, 4.8)), look=look | small, roof=roof)


def others(m: K.Campus, features: list[dict], owned, use, folder: Path, drawn=()) -> None:
    """The houses without a name, and those that only the survey shows. use(name, tags, shape, storeys, walls) tells what they are for. drawn are parts of named houses that stand outside their outline."""
    walls = [m.shape(f) for f in features if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 3 and np.abs(m.points(f)).max() < 1500]
    houses = [(f["tags"], m.shape(f), height_of(folder, m.shape(f).centroid.coords[0]) or number(f["tags"].get("height")), "R") for f in features if owned(f) and f["tags"].get(PLAIN)]
    known = union_all([*walls, *drawn])
    for entry in surveyed(folder)["houses"]:
        shape = Polygon(entry["ring"])
        if known.intersection(shape).area < 0.25 * shape.area:  # else the map has learned of it
            houses.append(({}, shape, entry["height"], entry["walls"]))
    solid = [m.shape(f) for f in features if f["kind"] == "building" and f["type"] != "roof" and f["shape"] == "area" and len(f["points"]) > 3 and np.abs(m.points(f)).max() < 1500] + [h[1] for h in houses]
    m.built = STRtree(solid + m.stands(features))
    for tags, shape, height, code in houses:
        if any(s.area > shape.area * 1.05 and s.intersection(shape).area > 0.8 * shape.area for s in solid):
            continue  # a part that the map draws inside a house
        if shape.area < 47.0:  # no stair has room in it: a shed, and the survey measured the roof of its neighbour
            height = min(height or 3.3, 4.0)
        given = str(tags.get("building:levels", ""))
        spec = ordinary(shape, height or 0.7 + 3.3 * (int(given) if given.isdigit() else 1), code)
        name = tags.get("name", "")
        label, kind, own = use(name, tags, shape, spec["storeys"], code)
        with m.house(label, shape, kind, **own):
            raise_block(m, shape, spec, name)


# Houses with a builder of their own that takes its blocks from mass(): storeys and metres per storey, for tools/tiers.py.
STEPPED = {"台達館": (9, 4.1), "第二綜合大樓": (8, 3.7), "第三綜合大樓": (9, 3.6), "生命科學一館": (7, 3.2), "生命科學二館": (6, 3.6), "工科館": (4, 4.5), "清華會館": (10, 3.3), "第二招待所": (8, 3.1)}


@lru_cache(1)
def tiers() -> dict:
    """The steps of the named houses of both campuses, see tools/tiers.py."""
    return json.loads((Path(__file__).parent / "tiers.json").read_text("utf-8"))


def as_surveyed(shape: Polygon, spec: dict, name: str) -> dict:
    """The entry of the table with the storeys that the national 3D map shows: their height, and how far each reaches."""
    plan = next((p for p in tiers().get(name, ()) if np.hypot(*(np.array(p["spot"]) - shape.centroid.coords[0])) < 8), None)
    if plan is None or "steps" in spec:
        return spec
    look, extra = dict(spec["look"]), plan["sh"] - 3.7
    if spec.get("counted"):  # somebody has counted the storeys, and the survey tells only their height
        plan = _counted(plan, spec["storeys"], spec.get("sunk", 0.0))
        extra = plan["sh"] - 3.7
    if extra > 0:  # high storeys of laboratories have more wall above their windows
        look["head"], look["sill"] = look.get("head", 0.45) + 0.55 * extra, look.get("sill", 0.95) + 0.15 * extra
    if plan["edge"] > 1.4:  # a wall hides the machines on the roof
        look["parapet"] = plan["edge"]
    steps = [(first, count, shapely.union_all([Polygon(rings[0], rings[1:]).buffer(0) for rings in parts]).intersection(shape)) for first, count, parts in plan["steps"]]
    return {**spec, "storeys": plan["storeys"], "sh": plan["sh"], "look": look, "first": plan["first"], "steps": steps}


def _counted(plan: dict, count: int, sunk: float) -> dict:
    """An entry of the survey with another number of storeys in the same height. sunk: metres from the floor of its lowest storey up to the ground that the survey measured from."""
    full = plan["storeys"] * plan["sh"] + sunk
    sh = min(full / count, 3.6)
    at = lambda k: round((k * plan["sh"] + sunk) / sh)
    steps, first = [], min(at(plan["first"]), count)
    for k, n, area in plan["steps"]:
        on_roof = k >= plan["storeys"]
        low, high = max(at(k), count if on_roof else 1), at(k + n)
        high = max(high, low + 1) if on_roof else min(high, count)
        if high > low:
            steps.append((low, high - low, area))
    return {**plan, "storeys": count, "sh": sh, "first": count if not steps or steps[0][0] >= count else first, "steps": steps}


def joined(wings: list[Polygon], spec: dict, name: str) -> tuple[Polygon, dict]:
    """A house whose map shows every wing by itself, as one outline and one entry of the table.

    All wings get storeys of the same height, so that their floors meet. Passages are as high as the lower of the wings they join.
    """
    plans = [min(tiers()[name], key=lambda p: np.hypot(*(np.array(p["spot"]) - wing.centroid.coords[0]))) for wing in wings]
    large = [wing.area > 30 for wing in wings]
    sh = float(np.average([p["sh"] for p in plans], weights=[wing.area * size for wing, size in zip(wings, large)]))
    tall = [round(p["storeys"] * p["sh"] / sh) if size else 0 for p, size in zip(plans, large)]
    tall = [t or min(other for other, wing in zip(tall, wings) if other and wing.distance(passage) < 0.5) for t, passage in zip(tall, wings)]
    wings = [wing if size else wing.buffer(0.45, join_style="mitre") for wing, size in zip(wings, large)]  # their thick walls would leave too little to walk in
    levels = sorted(set(tall))
    steps = [(low, high - low, _together([wing for wing, t in zip(wings, tall) if t >= high])) for low, high in zip(levels, levels[1:])]
    top = levels[-2] if steps and steps[-1][2].area < 150 else levels[-1]  # what only the core reaches are the machines of the lifts and the tanks
    return _together(wings), {**spec, "storeys": top, "sh": sh, "first": levels[0], "steps": steps}


def _together(shapes: list[Polygon]) -> Polygon:
    """Outlines that touch as one, without the hair cracks between them."""
    return shapely.union_all([s.buffer(0.05, join_style="mitre") for s in shapes]).buffer(-0.05, join_style="mitre")


def parts(spec: dict, shape: Polygon) -> list[tuple]:
    """The blocks of a house from the ground up: outline, first storey, number of storeys, and what stands on it. Towers on the roof come last."""
    rows = [(0, spec.get("first", spec["storeys"]), shape), *spec.get("steps", ())]
    found = []
    for (first, count, area), above in zip(rows, [*(r[2] for r in rows[1:]), None]):
        for part in getattr(area, "geoms", [area]):
            if part.geom_type == "Polygon" and (first == 0 or part.area > 20):
                found.append((part, first, count, above if above is not None and above.intersects(part) else None))
    return found


def _roomy(part: Polygon) -> bool:
    """Whether what the survey counts as standing on the roof is a storey: broad and solid as the tower of 綜合一館, no frame around machines as on 田家炳光電大樓."""
    return part.area > 300 and part.buffer(-4.0).area > 0.2 * part.area


def mass(m: K.Campus, shape: Polygon, spec: dict, name: str, base: float | None = None) -> tuple[float, dict]:
    """The blocks of a house, as high as the survey says. Returns the height of its lowest floor, and the entry they follow."""
    spec = as_surveyed(shape, spec, name)
    sh, roof = spec["sh"], spec.get("roof", K.ROOF)
    if base is None and spec.get("sunk"):  # its lowest storey opens towards the foot of the slope
        base = float(np.percentile(m.at(*np.asarray(shape.exterior.segmentize(4.0).coords)[:, :2].T), 5)) + K.CUT
    for part, first, count, above in parts(spec, shape):
        if first == 0:
            base, _ = K.block(m, part, count, sh, base=base, roof=roof, over=above, rail=spec["look"].get("parapet", 1.0) < 1.4, **spec["look"])
        elif first < spec["storeys"] or _roomy(part):
            K.block(m, part, count, sh, base=base + first * sh, foot=base + first * sh, roof=roof, over=above, below=shape, rail=spec["look"].get("parapet", 1.0) < 1.4, **spec["look"])
        else:  # stairs, lifts and tanks on the roof
            K.block(m, part, count, sh, base=base + first * sh, foot=base + first * sh, roof=roof, over=above, inside=False, **{**spec["look"], "blank": range(0, 360, 45), "parapet": 0.5, "pipes": False, "units": 0.0})
    return base, spec


def raise_block(m: K.Campus, shape: Polygon, spec: dict, name: str) -> tuple[float, float]:
    """A building from the table with its entrance."""
    base, spec = mass(m, shape, spec, name)
    top = base + spec["storeys"] * spec["sh"]
    wall, surface = spec["look"].get("wall", K.WHITE), spec["look"].get("surface", "plaster")
    if "door" in spec:
        options = dict(colour=wall, surface=surface, up=spec.get("up", 0)) | spec.get("porch", {})
        place, heading, z = K.entrance(m, shape, *spec["door"], base, spec["sh"], spec.get("wide", 4.0), spec.get("deep", 2.6), min(3.2, spec["sh"] - 0.2), **options)
        words, size = spec.get("letters", (name, 0.0))
        if size:
            K.write(m, words, (*(place + 0.08 * K.outward(heading) + 0.62 * spec.get("wide", 4.0) * K.rightward(heading)), z + 5.6), heading, size, surface="gold", colour=K.GOLD, font="kai", vertical=True)
    if "yard" in spec and m.open is not None:  # a back door into a yard that the house closes all round
        # A partial or older outline may have no wall at the surveyed back door.
        yard = Point(spec["yard"])
        parts_ = K.whole(shape.intersection(yard.buffer(9.0)))
        if parts_ and shape.boundary.distance(yard) < 1.0:
            if not m.open.doors:
                K.way_in(m, m.open)
            K.entrance(m, min(parts_, key=yard.distance), *spec["yard"], base, spec["sh"], 2.4, 1.8, 2.6, wall, surface, posts_=False, stone=None, wing=0.6, guide=False)
    if "bridge" in spec:  # from the road on the slope a footbridge leads to the storey above
        K.door(m, *spec["bridge"], K.compass(*K.front(shape, 270, near=spec["bridge"])), 1.4, base + spec["sh"], 2.1)
    return base, top
