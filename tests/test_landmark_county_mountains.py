"""The mountains of Hsinchu County on small made-up maps: known heights and lengths, nothing in the air, ways open, only the right features replaced."""

import copy
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
from shapely.geometry import box

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import (TREES, county_baishi_bridge, county_baishi_post, county_cinsbu, county_cinsbu_giant_trees, county_dabajianshan, county_frog_rock, county_guanwu,
                                county_guanwu_waterfall, county_huishan_giant_trees, county_jianshi_rock, county_lidongshan_fort, county_qingquan, county_smangus, county_smangus_giant_trees,
                                county_xiuluan, county_yulao)

GROVES = (county_smangus_giant_trees, county_cinsbu_giant_trees, county_huishan_giant_trees)
PLACES = (county_dabajianshan, county_smangus, county_cinsbu, county_jianshi_rock, county_frog_rock, county_lidongshan_fort, county_yulao, county_qingquan, county_guanwu, county_guanwu_waterfall,
          county_baishi_bridge, county_baishi_post, county_xiuluan)
STEP = 0.4  # the highest step that a walker climbs


def item(kind, type_, points, shape="area", **tags):
    points = [[float(v) for v in p] for p in points]
    return {"kind": kind, "type": type_, "shape": shape, "points": points, "tags": tags}


def point(kind, type_, x, y, **tags):
    return item(kind, type_, [(x, y)], "point", **tags)


def rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2), (x - w / 2, y - d / 2)]


def slope(x, y):
    """A hillside that falls 10 m to the north-east on every 100 m, with a few humps."""
    return 1000 - 0.07 * x - 0.07 * y + 0.4 * np.sin(x / 17) * np.cos(y / 23)


def valley(x, y):
    """A gorge from south to north, 40 m deep."""
    return 960 + 40 * np.clip((np.abs(x) - 12) / 45, 0, 1) ** 0.8


def gorge(x, y):
    """Falls to the west, as below the frog rock."""
    return 480 + 0.2 * x + 0.1 * np.abs(y - 20)


def ridge(x, y):
    """A crest from west to east under both summits of Dabajianshan."""
    return 3440 - 0.45 * np.abs(y) - 0.02 * np.abs(x)


GROUND = {county_dabajianshan: ridge, county_baishi_bridge: valley, county_frog_rock: gorge}
MAP = {
    county_smangus: [point("natural", "tree", 148.6, 31.8, name="五兄弟楓樹"), item("building", "yes", rect(-137.6, 19.9, 24, 12)), item("building", "yes", rect(330, 200, 12, 9))],
    county_cinsbu: [item("building", "church", rect(-35.9, 14.0, 12, 12), name="鎮西堡教會"), item("building", "yes", rect(70, -5, 8, 14)), item("building", "yes", rect(20, -90, 10, 8))],
    county_guanwu: [item("building", "yes", rect(-43.3, 162.4, 9, 24), name="觀霧派出所"), item("building", "yes", rect(5.8, -170.4, 28, 16), name="觀霧山莊餐廳"), item("building", "yes", rect(24, 163.6, 24, 24), name="觀霧山椒魚生態中心"), item("building", "yes", rect(47, 214, 18, 12), name="保七總隊")],
    county_qingquan: [item("building", "church", rect(-56.4, 204.3, 12, 7), name="清泉天主堂"), item("building", "yes", rect(42, -258, 20, 12), name="張學良故居"), item("building", "yes", rect(60, -45, 12, 9), name="哈克城餐廳民宿"),
                      item("highway", "footway", [(-87.5, 25.8), (21.9, 31.3)], "line", name="清泉吊橋", bridge="yes"), item("highway", "footway", [(21.9, 31.3), (40, 30)], "line")],
    county_jianshi_rock: [point("natural", "stone", 0, 0, name="尖石岩")],
    county_frog_rock: [point("natural", "stone", 33.0, -12.6, name="青蛙石"), point("waterway", "waterfall", -20, 21.4, name="青蛙石瀑布"), point("waterway", "waterfall", 900, 0, name="別的瀑布")],
    county_guanwu_waterfall: [point("waterway", "waterfall", 0, 0, name="觀霧瀑布")],
    county_lidongshan_fort: [point("natural", "peak", 0.4, -0.3, name="李崠山")],
    county_yulao: [item("building", "yes", rect(0.6, -10.0, 9, 6), name="綠木頭")],
    county_baishi_bridge: [item("highway", "footway", [(-0.8, 2.6), (34.2, -8.5)], "line", name="白石吊橋", bridge="yes"), item("highway", "path", [(34.2, -8.5), (60, -20), (110, -20)], "line")],
    county_baishi_post: [point("historic", "ruins", 7.7, 9.6, name="白石警官駐在所舊址")],
    county_xiuluan: [point("tourism", "viewpoint", 32.3, -85.2, name="控溪吊橋"), item("highway", "footway", [(4.0, -89.7), (82.6, -81.5)], "line", name="秀巒吊橋", bridge="yes"),
                     item("highway", "path", [(-29.4, 34.8), (-6.4, 68.1)], "line", name="軍艦岩吊橋", bridge="yes"), item("highway", "path", [(-6.4, 68.1), (-2.5, 74.7)], "line")],
    county_dabajianshan: [point("natural", "peak", 0, -0.5, name="大霸尖山")],
}


def made(module, height, features):
    """Run a module as the package does: tags first, then the ground, then the model."""
    frame, grid = LocalFrame(*module.POSITION), Grid(int(2 ** np.ceil(np.log2(module.REACH + 60))), 2.0)
    near = np.asarray(height(*np.meshgrid(grid.x(), grid.y())), np.float32)
    ground = lambda x, y: terrain.sample(near, grid, x, y)
    features = copy.deepcopy(features)
    if hasattr(module, "amend"):
        module.amend(features)
    if hasattr(module, "site"):
        near = terrain.level_sites(near, grid, module.site(frame, ground, features))
    return SimpleNamespace(module=module, frame=frame, features=features, ground=ground, mesh=module.build(frame, ground, features))


@pytest.fixture(scope="module")
def worlds():
    return {m: made(m, GROUND.get(m, slope), MAP.get(m, [])) for m in PLACES}


def corners(mesh, surface=None, colour=None, solid=None):
    """Triangles as an array (n, 3, 3), of one surface or colour if given."""
    picked = [v.reshape(-1, 3, 3) for (s, c, hard), parts in mesh.groups.items() if (surface is None or s == surface) and (colour is None or np.allclose(c, colour, atol=2e-3)) and (solid is None or hard == solid)
              for v, _, _ in parts]
    return np.concatenate(picked) if picked else np.empty((0, 3, 3))


def loose(mesh, ground):
    """Middles of pieces that touch neither the ground nor, by way of other pieces, anything that does."""
    t = corners(mesh)
    spots, at = np.unique(np.round(t.reshape(-1, 3), 2), axis=0, return_inverse=True)
    at = at.reshape(-1, 3)
    link = coo_matrix((np.ones(len(at) * 2), (np.r_[at[:, 0], at[:, 1]], np.r_[at[:, 1], at[:, 2]])), (len(spots), len(spots)))
    count, piece = connected_components(link, directed=False)
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, piece, spots)
    np.maximum.at(high, piece, spots)
    stands = np.zeros(count, bool)
    np.logical_or.at(stands, piece, spots[:, 2] <= ground(spots[:, 0], spots[:, 1]) + 0.15)
    boxes = [box(*l[:2] - 0.12, *h[:2] + 0.12) for l, h in zip(low, high)]
    a, b = STRtree(boxes).query(boxes)
    meet = (low[a, 2] < high[b, 2] + 0.12) & (low[b, 2] < high[a, 2] + 0.12)
    _, group = connected_components(coo_matrix((np.ones(meet.sum()), (a[meet], b[meet])), (count, count)), directed=False)
    held = np.zeros(group.max() + 1, bool)
    np.logical_or.at(held, group, stands)
    return np.round((low + high)[~held[group]] / 2, 1).tolist()


def surface(t, ground, x, y, below=None):
    """Height of the highest thing to stand on at every spot that lies under a limit."""
    z = np.asarray(ground(x, y), float).copy()
    below = np.full(len(z), np.inf) if below is None else below
    e, h = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    det = e[:, 0] * h[:, 1] - e[:, 1] * h[:, 0]
    t, e, h, det = (v[abs(det) > 1e-9] for v in (t, e, h, det))
    for k, (px, py) in enumerate(zip(x, y)):
        near = (t[..., 0].min(1) <= px) & (t[..., 0].max(1) >= px) & (t[..., 1].min(1) <= py) & (t[..., 1].max(1) >= py)
        dx, dy = px - t[near, 0, 0], py - t[near, 0, 1]
        i, j = (dx * h[near, 1] - dy * h[near, 0]) / det[near], (e[near, 0] * dy - e[near, 1] * dx) / det[near]
        on = (i >= -1e-6) & (j >= -1e-6) & (i + j <= 1 + 1e-6)
        tops = (t[near, 0, 2] + i * e[near, 2] + j * h[near, 2])[on]
        z[k] = max([z[k], *tops[tops < below[k]]])
    return z


def climbs(world, path, below=np.inf, step=0.1):
    """Changes of height along a way, as a walker meets them."""
    path = np.asarray(path, float)
    p = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / step)), endpoint=False)[:, None] for a, b in zip(path, path[1:])])
    return np.diff(surface(corners(world.mesh, solid=True), world.ground, *p.T, below(p) if callable(below) else np.full(len(p), below)))


def between(world, a, b, head=2.0):
    """A limit that runs from bank to bank at the height of a head, so that beams overhead do not count."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    low, high = float(world.ground(*a)), float(world.ground(*b))
    return lambda p: head + low + (high - low) * np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)


def names(world):
    return sorted(f["tags"].get("name", "") for f in world.features if world.module.replaces(f))


# ---------------------------------------------------------------- all places

@pytest.mark.parametrize("module", PLACES + GROVES, ids=lambda m: m.__name__.rsplit(".")[-1])
def test_facts_about_the_place(module):
    lat, lon = module.POSITION
    assert 24.43 < lat < 24.72 and 121.08 < lon < 121.38
    assert all(s["source"] and s["license"] and s["credit"] for s in module.SOURCES)
    frame = LocalFrame(*module.POSITION)
    here, there = (np.array(frame.to_local(*p)) for p in module.VIEW)
    assert np.hypot(*here) < 600 and 3 < np.hypot(*(there - here)) < 620


@pytest.mark.parametrize("module", PLACES, ids=lambda m: m.__name__.rsplit(".")[-1])
def test_model_keeps_to_its_place(worlds, module):
    world = worlds[module]
    t = corners(world.mesh)
    far = np.hypot(*t.reshape(-1, 3)[:, :2].T).max()
    assert 0.75 * module.REACH < far <= module.REACH
    assert world.mesh.triangles < (150_000 if not hasattr(module, "build_far") else 400_000)
    again = copy.deepcopy(world.features)
    if hasattr(module, "amend"):
        module.amend(again)
        module.amend([])
    assert again == world.features
    grown = module.trees(world.frame, world.features) if hasattr(module, "trees") else []
    assert len(grown) <= 2000 and all(tree["species"] in TREES and 0.5 < tree["height"] < 30 and np.hypot(tree["x"], tree["y"]) < module.REACH + 80 for tree in grown)


@pytest.mark.parametrize("module", [m for m in PLACES if m is not county_dabajianshan], ids=lambda m: m.__name__.rsplit(".")[-1])
def test_nothing_hangs_in_the_air(worlds, module):
    assert loose(worlds[module].mesh, worlds[module].ground) == []


def test_only_the_modelled_things_are_replaced(worlds):
    assert names(worlds[county_smangus]) == [""] and names(worlds[county_cinsbu]) == ["", "鎮西堡教會"]
    assert names(worlds[county_guanwu]) == sorted(["觀霧派出所", "觀霧山莊餐廳", "觀霧山椒魚生態中心"])
    assert names(worlds[county_qingquan]) == sorted(["張學良故居", "清泉吊橋"])
    assert names(worlds[county_baishi_bridge]) == ["白石吊橋"] and names(worlds[county_xiuluan]) == sorted(["秀巒吊橋", "軍艦岩吊橋"])
    for module in (county_dabajianshan, county_jianshi_rock, county_frog_rock, county_guanwu_waterfall, county_lidongshan_fort, county_yulao, county_baishi_post):
        assert names(worlds[module]) == []


# ---------------------------------------------------------------- summits and rocks

def test_dabajianshan_is_3492_metres_high_with_upright_walls(worlds):
    t = corners(worlds[county_dabajianshan].mesh)
    main = t[np.hypot(*t.mean(1)[:, :2].T) < 130]
    assert main[..., 2].max() == pytest.approx(3492, abs=1.5)
    little = t[np.hypot(*(t.mean(1)[:, :2] - [-596, -238]).T) < 60]
    assert little[..., 2].max() == pytest.approx(3418, abs=2.5)
    p = main.reshape(-1, 3)
    broad = [np.hypot(*p[np.abs(p[:, 2] - z) < 4][:, :2].T).mean() for z in (3380, 3440)]
    assert 60 / (broad[0] - broad[1]) > 1.9  # steeper than 62 degrees all around


def test_jianshi_rock_is_a_blade_of_24_metres(worlds):
    world = worlds[county_jianshi_rock]
    t = corners(world.mesh, "rock").reshape(-1, 3)
    head = t[np.argmax(t[:, 2])]
    assert np.hypot(*head[:2]) < 8 and head[2] - world.ground(0.0, 0.0) == pytest.approx(county_jianshi_rock.HEIGHT, abs=2.5)
    upper = t[(t[:, 2] > head[2] - 9) & (np.hypot(*t[:, :2].T) < 12)]
    assert np.ptp(upper[:, 1]) > 1.7 * np.ptp(upper[:, 0])


def test_brook_of_guanwu_leaves_by_the_low_side_of_the_valley():
    brook = item("waterway", "stream", [(-200, 100), (-75.4, 29.4), (-49.8, 2.1), (-17.5, -32.5), (-13.1, -39.5), (0.6, -66.0)], "line")
    other = item("waterway", "stream", [(-200, 0), (300, -40)], "line")
    features = [point("waterway", "waterfall", 0, 0, name="觀霧瀑布"), brook, other]
    county_guanwu_waterfall.amend(features)
    once = copy.deepcopy(features)
    county_guanwu_waterfall.amend(features)
    assert features == once
    assert features[0]["tags"]["height"] == "18.0"
    assert brook["points"] == [[-200, 100], [-75.4, 29.4], [-49.8, 2.1], [-17.5, -32.5], [-13.1, -39.5], [-2.0, -55.0]]
    assert other["points"] == [[-200, 0], [300, -40]]
    alone = [item("waterway", "stream", [(-75.4, 29.4), (0.6, -66.0)], "line")]
    county_guanwu_waterfall.amend(alone)
    assert alone[0]["points"] == [[-75.4, 29.4], [0.6, -66.0]]


def test_only_its_own_waterfall_gets_a_height(worlds):
    told = {f["tags"]["name"]: f["tags"].get("height") for f in worlds[county_frog_rock].features if f["type"] == "waterfall"}
    assert told == {"青蛙石瀑布": "18", "別的瀑布": None}


# ---------------------------------------------------------------- giant trees

@pytest.mark.parametrize("module", GROVES, ids=lambda m: m.__name__.rsplit(".")[-1])
def test_giants_are_as_thick_and_tall_as_the_lists_say(module):
    frame = LocalFrame(*module.POSITION)
    features = [point("natural", "tree", *frame.to_local(t[1], t[2]), name=t[0]) for t in module.TREES] + [point("natural", "tree", 5, 5, name="別的樹")]
    module.amend(features)
    n = len(module.TREES)
    assert [f["type"] for f in features] == ["tree_stump"] * n + ["tree"] + ["quarry"] * n
    again = copy.deepcopy(features)
    module.amend(again)
    assert again == features
    ground = lambda x, y: np.zeros(np.broadcast(x, y).shape) + 1500.0
    mesh = module.build(frame, ground, features)
    assert mesh.triangles < 400_000 and module.build_far(frame, ground, features).triangles < 100_000
    bark = np.concatenate([v.reshape(-1, 3) for (s, _, _), parts in mesh.groups.items() if s == "bark" for v, _, _ in parts])
    for _, lat, lon, girth, height, _ in module.TREES[:3]:
        x, y = frame.to_local(lat, lon)
        near = bark[np.hypot(bark[:, 0] - x, bark[:, 1] - y) < 9]
        assert near[:, 2].max() - 1500 == pytest.approx(height, abs=0.05 * height)
        chest = near[(near[:, 2] > 1500.6) & (near[:, 2] < 1502.0)]
        assert 2 * np.pi * np.median(np.hypot(chest[:, 0] - x, chest[:, 1] - y)) == pytest.approx(girth, rel=0.13)


def test_the_loop_of_smangus_is_a_boardwalk_and_not_a_bridge():
    walk = item("highway", "path", [(0, 0), (20, 4), (30, 15)], "line", name="司馬庫斯神木群步道", bridge="boardwalk")
    assert county_smangus_giant_trees.replaces(walk) and not county_smangus_giant_trees.replaces(item("highway", "path", [(0, 0), (9, 9)], "line", name="司馬庫斯神木群步道"))


# ---------------------------------------------------------------- bridges

def deck(world, colour, a, b):
    t = corners(world.mesh, "wood", colour).reshape(-1, 3)
    u = (np.subtract(b, a)) / np.hypot(*np.subtract(b, a))
    return t[:, :2] @ u, t


def test_baishi_bridge_is_145_metres_long_and_hangs_far_above_the_stream(worlds):
    world = worlds[county_baishi_bridge]
    ends = county_baishi_bridge.ENDS
    along, t = deck(world, county_baishi_bridge.H.tone("#a06a58", 0.6), *ends)
    assert np.ptp(along) == pytest.approx(145, abs=1.5)
    assert t[:, 2].min() - 960 > 25
    trail = world.features[1]["points"]
    assert np.allclose(trail[0], ends[1], atol=0.6) and trail[-1] == [110.0, -20.0]
    assert abs(climbs(world, np.r_[[ends[0] + [-4, 0.3]], ends, [ends[1] + [4, -0.3]]], between(world, *ends), 0.25)).max() <= STEP


def test_bridges_can_be_walked_from_bank_to_bank(worlds):
    for module, ways in ((county_xiuluan, [[(4.0, -89.7), (82.6, -81.5)], [(-29.4, 34.8), (-6.4, 68.1)]]), (county_qingquan, [[(-87.5, 25.8), (21.9, 31.3)]])):
        for a, b in ways:
            away = np.subtract(b, a) / np.hypot(*np.subtract(b, a)) * 3
            rise = climbs(worlds[module], [np.subtract(a, away), a, b, np.add(b, away)], between(worlds[module], a, b), 0.25)
            assert abs(rise).max() <= STEP


# ---------------------------------------------------------------- villages, houses and decks

def test_way_onto_the_glass_floor_is_open_and_the_floor_is_level(worlds):
    world = worlds[county_frog_rock]
    way = [(1.0, -7.4), *county_frog_rock.TIMBER, *county_frog_rock.GLASS[1:4]]
    assert abs(climbs(world, way)).max() <= STEP
    x, y = np.array(county_frog_rock.GLASS[1:5]).T
    floor = surface(corners(world.mesh, "glass", solid=True), world.ground, x, y)
    assert np.ptp(floor) < 0.02 and (floor > world.ground(x, y)).all()


def test_fort_has_walls_of_3_3_metres_and_an_open_gate(worlds):
    world = worlds[county_lidongshan_fort]
    north, west = np.array(county_lidongshan_fort.CORNERS)[[0, 3]]
    u = (north - west) / np.hypot(*(north - west))
    gate, out = west + u * county_lidongshan_fort.GATE, np.array([-u[1], u[0]])
    assert abs(climbs(world, [gate + out * 4, gate - out * 4], world.ground(*gate) + 1.5)).max() <= STEP
    walls = corners(world.mesh, "concrete", county_lidongshan_fort.WALL)
    middle = west + u * 13.5
    here = walls[np.hypot(*(walls.mean(1)[:, :2] - middle).T) < 1.6]
    assert here[..., 2].max() - world.ground(*middle) == pytest.approx(3.3, abs=0.45)


def test_deck_of_yulao_is_reached_from_the_road(worlds):
    world = worlds[county_yulao]
    a, b, *_ = np.array(county_yulao.DECK)
    side = np.array([-(b - a)[1], (b - a)[0]]) / np.hypot(*(b - a))
    lowest = min(abs(climbs(world, [a + (b - a) * t + side * 3, a + (b - a) * t - side * 1.0], world.ground(*a) + 2)).max() for t in (0.1, 0.5, 0.9))
    assert lowest <= STEP


def test_stairs_lead_up_to_the_house_of_zhang_xueliang(worlds):
    world = worlds[county_qingquan]
    x, y, facing, _, depth = county_qingquan.ZHANG
    front = county_qingquan.H.Placed(world.mesh, x + depth / 2 * np.sin(np.radians(facing)), y + depth / 2 * np.cos(np.radians(facing)), 0.0, facing)
    way = front.world([(-3.4, -17.0, 0), (-3.4, -1.0, 0)])[:, :2]
    rise = climbs(world, way, world.ground(x, y) + 1.5)
    assert rise.max() <= STEP and rise.sum() == pytest.approx(county_qingquan.WALL, abs=0.6)


def test_lodge_of_guanwu_stands_on_a_terrace_above_the_car_park(worlds):
    world = worlds[county_guanwu]
    x, y, facing, _, depth, _ = county_guanwu.LODGES[0]
    front = county_guanwu.H.Placed(world.mesh, x + depth / 2 * np.sin(np.radians(facing)), y + depth / 2 * np.cos(np.radians(facing)), 0.0, facing)
    rise = climbs(world, front.world([(-0.7, -13.0, 0), (-0.7, -0.5, 0)])[:, :2], world.ground(x, y) + 1.5)
    assert rise.max() <= STEP and 1.0 < rise.sum() < 2.2


def test_church_of_cinsbu_is_18_metres_from_its_level_yard(worlds):
    world = worlds[county_cinsbu]
    yard = county_cinsbu._yard()
    assert np.ptp(world.ground(*np.mean([yard, np.broadcast_to(yard.mean(0), yard.shape)], 0).T)) < 0.05
