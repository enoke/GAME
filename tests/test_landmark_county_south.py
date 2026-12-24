"""The southern hills of Hsinchu County on small made-up maps: known heights and lengths, nothing in the air, ways open, only the right features replaced."""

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
from worldgen.landmarks import _county_south_houses as houses
from worldgen.landmarks import _hsinchu_parts as H
from worldgen.landmarks import (TREES, county_baoshan_bridges, county_baoshan_reservoir, county_baoshan_second_reservoir, county_beipu, county_beipu_cold_spring, county_fengxiang_waterfall,
                                county_hexing_station, county_itri, county_maitreya, county_neiwan, county_panlong_bridge, county_shuqilin_hall, county_wuzhi_guanyin_temple, county_wuzhishan,
                                county_xiao_rusong, county_ximaopu_bridge, county_zhudong_market, county_zhudong_station)

PLACES = (county_beipu, county_neiwan, county_maitreya, county_ximaopu_bridge, county_zhudong_station, county_zhudong_market, county_xiao_rusong, county_itri, county_shuqilin_hall, county_hexing_station,
          county_panlong_bridge, county_fengxiang_waterfall, county_baoshan_reservoir, county_baoshan_bridges, county_baoshan_second_reservoir, county_beipu_cold_spring, county_wuzhishan,
          county_wuzhi_guanyin_temple)
TOWNS = (county_beipu, county_neiwan, county_zhudong_market)  # long rows of houses from the survey
STEP = 0.4  # the highest step that a walker climbs


def item(kind, type_, points, shape="area", **tags):
    points = [[float(v) for v in p] for p in points]
    return {"kind": kind, "type": type_, "shape": shape, "points": points, "tags": tags}


def rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2), (x - w / 2, y - d / 2)]


def at(module, outline):
    """Outline in latitude and longitude, in metres from the place."""
    return [LocalFrame(*module.POSITION).to_local(*p) for p in outline]


def around(module, spot, w, d):
    return rect(*LocalFrame(*module.POSITION).to_local(*spot), w, d)


def plain(x, y):
    """Almost level, as the towns are."""
    return 100 + 0.008 * x + 0.006 * y


def river(module, a, b, deep):
    """A valley of the given depth between two points of the map."""
    a, b = (np.array(LocalFrame(*module.POSITION).to_local(*p)) for p in (a, b))
    half = np.hypot(*(b - a)) / 2
    u = (b - a) / (2 * half)
    return lambda x, y: 100 - deep * np.clip((half - 1 - np.abs((x - (a + b)[0] / 2) * u[0] + (y - (a + b)[1] / 2) * u[1])) / (half * 0.5), 0, 1)


def fall(x, y):
    """The upper stream, and 13 m below it the pool."""
    return 297 - 13 * np.clip((x - county_fengxiang_waterfall.BRINK[0]) / 6, 0, 1)


def dam(x, y):
    """The lake of the second reservoir on the east side of its dam, whose top lies at 154 m."""
    return np.where((x > 45) & (y < 40) & (y > -200), 121.0, 154.0)


GROUND = {
    county_neiwan: river(county_neiwan, *county_neiwan.BRIDGE[1], 14),
    county_ximaopu_bridge: lambda x, y: river(county_ximaopu_bridge, *county_ximaopu_bridge.ENDS, 12)(x, y) - 25.5,
    county_panlong_bridge: river(county_panlong_bridge, *county_panlong_bridge.ENDS, 20),
    county_fengxiang_waterfall: fall,
    county_baoshan_second_reservoir: dam,
    county_wuzhishan: lambda x, y: 860 - 0.12 * (y - x),  # the temples look down to the north-west
}
FAR = rect(900, 900, 20, 12)
MAP = {
    county_beipu: [item("building", "temple", at(county_beipu, county_beipu.TEMPLE[3]), name="北埔慈天宮"), item("building", "yes", around(county_beipu, (24.70112, 121.05808), 20, 9), name="下天水堂(新姜故居)"),
                   item("highway", "residential", at(county_beipu, [(24.70002, 121.0560), (24.69984, 121.0582)]), "line", name="北埔街"), item("building", "yes", FAR, name="北埔農會")],
    county_neiwan: [item("building", "train_station", at(county_neiwan, county_neiwan.STATION[2]), name="內灣車站"), item("building", "yes", at(county_neiwan, county_neiwan.CINEMA[2]), name="內灣戲院"),
                    item("highway", "footway", at(county_neiwan, county_neiwan.BRIDGE[1]), "line", name="內灣吊橋", bridge="yes"), item("highway", "residential", at(county_neiwan, [(24.7054, 121.1810), (24.7049, 121.1826)]), "line", name="中正路"),
                    item("building", "yes", FAR, name="內灣國小")],
    county_maitreya: [item("building", "yes", at(county_maitreya, county_maitreya.STATUE[1]), name="彌勒大佛"), item("building", "temple", around(county_maitreya, county_maitreya.ROUND[1], 34, 34), name="彌勒殿"), item("building", "yes", FAR)],
    county_ximaopu_bridge: [item("highway", "footway", at(county_ximaopu_bridge, county_ximaopu_bridge.ENDS), "line", name="細茅埔吊橋", bridge="yes"), item("highway", "footway", [(60, 60), (90, 90)], "line")],
    county_zhudong_station: [item("building", "train_station", at(county_zhudong_station, county_zhudong_station.OUTLINE), name="竹東"), item("building", "yes", FAR)],
    county_zhudong_market: [item("building", "church", at(county_zhudong_market, county_zhudong_market.CHURCH), name="竹東天主堂"), item("highway", "residential", [(-40, 60), (-40, -80)], "line", name="仁愛路"), item("building", "yes", FAR)],
    county_xiao_rusong: [item("building", "yes", FAR, name="竹東鎮公所")],
    county_itri: [item("building", "yes", rect(-39, 61, 30, 10), name="51館"), item("building", "yes", rect(48, -15, 10, 30), name="52館"), item("building", "yes", rect(-82, -77, 30, 10), name="53館"),
                  item("building", "yes", rect(300, 0, 40, 20), name="77館"), item("building", "yes", rect(-300, 0, 40, 20), name="64館"), item("building", "yes", rect(1500, 0, 40, 20), name="89館")],
    county_shuqilin_hall: [item("building", "yes", around(county_shuqilin_hall, county_shuqilin_hall.POSITION, 20, 20), name="樹杞林文化館"), item("building", "yes", FAR)],
    county_hexing_station: [item("building", "yes", at(county_hexing_station, county_hexing_station.HOUSE), name="合興車站"), item("railway", "disused", [(-60, -20), (60, 40)], "line"), item("building", "yes", FAR)],
    county_panlong_bridge: [item("highway", "footway", at(county_panlong_bridge, county_panlong_bridge.ENDS), "line", name="攀龍吊橋", bridge="yes")],
    county_fengxiang_waterfall: [item("waterway", "waterfall", [(14.7, -6.0)], "point", name="豐鄉瀑布"), item("building", "yes", rect(60, 60, 10, 10))],
    county_baoshan_reservoir: [item("building", "yes", rect(20, -40, 10, 10)), item("natural", "water", rect(0, -120, 200, 100), name="寶山水庫")],
    county_baoshan_bridges: [item("highway", "footway", at(county_baoshan_bridges, county_baoshan_bridges.BRIDGES["寶湖吊橋"][0]), "line", name="寶湖吊橋", bridge="yes"), item("highway", "footway", [(0, 0), (50, 0)], "line", bridge="yes")],
    county_baoshan_second_reservoir: [item("man_made", "tower", rect(*county_baoshan_second_reservoir.TOWER, 14, 14)), item("highway", "service", [county_baoshan_second_reservoir.SHORE, county_baoshan_second_reservoir.TOWER], "line", bridge="yes"),
                                      item("highway", "service", [county_baoshan_second_reservoir.NORTH_END, county_baoshan_second_reservoir.SOUTH_END], "line", bridge="yes"), item("building", "yes", FAR)],
    county_beipu_cold_spring: [item("highway", "path", [(-60, 80), (-70, 40)], "line"), item("building", "yes", FAR)],
    county_wuzhishan: [item("building", "temple", rect(-65.3, 37.2, 20, 20), name="灶君堂"), item("building", "temple", rect(800, 0, 20, 20), name="別的廟")],
    county_wuzhi_guanyin_temple: [item("building", "temple", rect(-3, -8, 12, 12), name="五指山觀音寺"), item("building", "yes", FAR)],
}


def made(module, height, features):
    """Run a module as the package does: tags first, then the ground, then the model."""
    frame, grid = LocalFrame(*module.POSITION), Grid(256 if getattr(module, "REACH", 300) < 220 else 512, 2.0)
    near = np.asarray(height(*np.meshgrid(grid.x(), grid.y())), np.float32)
    ground = lambda x, y: terrain.sample(near, grid, x, y)
    features = copy.deepcopy(features)
    if hasattr(module, "amend"):
        module.amend(features)
    if hasattr(module, "site"):
        near = terrain.level_sites(near, grid, module.site(frame, ground, features))
    mesh = module._build(frame, ground, features, 1.0) if module is county_maitreya else module.build(frame, ground, features)  # the bronze in a coarse grid
    return SimpleNamespace(module=module, frame=frame, features=features, ground=ground, mesh=mesh)


@pytest.fixture(scope="module")
def worlds():
    """All places. The towns have only a few houses of each row, or the tests would take a minute."""
    with pytest.MonkeyPatch.context() as patch:
        for table in ("BEIPU", "NEIWAN", "ZHUDONG", "MARKET"):
            base, rows = getattr(houses, table)
            patch.setattr(houses, table, (base, rows[::max(1, len(rows) // 4)]))
        yield {m: made(m, GROUND.get(m, plain), MAP[m]) for m in PLACES}


def corners(mesh, surface=None, colour=None, solid=None):
    """Triangles as an array (n, 3, 3), of one surface or colour if given."""
    picked = [v.reshape(-1, 3, 3) for (s, c, hard), parts in mesh.groups.items() if (surface is None or s == surface) and (colour is None or np.allclose(c, colour, atol=2e-3)) and (solid is None or hard == solid)
              for v, _, _ in parts]
    return np.concatenate(picked) if picked else np.empty((0, 3, 3))


def loose(mesh, ground):
    """Middles of pieces that touch neither the ground nor, by way of other pieces, anything that does."""
    t = corners(mesh)
    spots, where = np.unique(np.round(t.reshape(-1, 3), 2), axis=0, return_inverse=True)
    where = where.reshape(-1, 3)
    link = coo_matrix((np.ones(len(where) * 2), (np.r_[where[:, 0], where[:, 1]], np.r_[where[:, 1], where[:, 2]])), (len(spots), len(spots)))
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


def surface(t, ground, x, y, below):
    """Height of the highest thing to stand on at every spot that lies under a limit."""
    z = np.asarray(ground(x, y), float).copy()
    t = t[(t[..., 0].max(1) >= x.min()) & (t[..., 0].min(1) <= x.max()) & (t[..., 1].max(1) >= y.min()) & (t[..., 1].min(1) <= y.max())]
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


def climbs(world, path, below, step=0.1):
    """Changes of height along a way, as a walker meets them. below is the height of the head."""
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


def short(module):
    return module.__name__.rsplit(".")[-1]


# ---------------------------------------------------------------- all places

@pytest.mark.parametrize("module", PLACES, ids=short)
def test_facts_about_the_place(module):
    lat, lon = module.POSITION
    assert 24.63 < lat < 24.79 and 120.97 < lon < 121.19
    assert all(s["source"] and s["license"] and s["credit"] for s in module.SOURCES)
    if hasattr(module, "VIEW"):
        here, there = (np.array(LocalFrame(*module.POSITION).to_local(*p)) for p in module.VIEW)
        assert np.hypot(*here) < 350 and 3 < np.hypot(*(there - here)) < 350


@pytest.mark.parametrize("module", PLACES, ids=short)
def test_model_keeps_to_its_place(worlds, module):
    world, reach = worlds[module], getattr(module, "REACH", 300)
    v = corners(world.mesh).reshape(-1, 3)
    assert np.isfinite(v).all() and np.abs(v[:, :2]).max() <= reach
    assert world.mesh.triangles < (150_000 if not hasattr(module, "build_far") else 400_000)
    again = copy.deepcopy(world.features)
    if hasattr(module, "amend"):
        module.amend(again)
        module.amend([])
    assert again == world.features
    grown = module.trees(world.frame, world.features) if hasattr(module, "trees") else []
    assert len(grown) <= 2000 and all(tree["species"] in TREES and 0.3 < tree["height"] < 30 and max(abs(tree["x"]), abs(tree["y"])) < reach + 80 for tree in grown)


@pytest.mark.parametrize("module", PLACES, ids=short)
def test_nothing_hangs_in_the_air(worlds, module):
    assert loose(worlds[module].mesh, worlds[module].ground) == []


@pytest.mark.parametrize("module", [county_ximaopu_bridge, county_zhudong_station, county_hexing_station, county_panlong_bridge, county_baoshan_bridges, county_baoshan_second_reservoir], ids=short)
def test_an_empty_map_is_enough(module):
    """These look for their outline or their ends on the map first."""
    world = made(module, GROUND.get(module, plain), [])
    assert world.mesh.triangles > 1000 and not any(module.replaces(f) for f in (item("building", "yes", FAR), item("highway", "footway", [(2000, 0), (2050, 0)], "line", bridge="yes"), item("natural", "tree", [(0, 0)], "point")))


def test_only_the_modelled_things_are_replaced(worlds):
    told = {county_beipu: ["北埔慈天宮"], county_neiwan: ["內灣吊橋", "內灣戲院", "內灣車站"], county_maitreya: ["彌勒大佛", "彌勒殿"], county_ximaopu_bridge: ["細茅埔吊橋"], county_zhudong_station: ["竹東"],
            county_zhudong_market: ["竹東天主堂"], county_xiao_rusong: [], county_shuqilin_hall: ["樹杞林文化館"], county_hexing_station: ["合興車站"], county_panlong_bridge: ["攀龍吊橋"], county_fengxiang_waterfall: [""],
            county_baoshan_reservoir: [], county_baoshan_bridges: ["寶湖吊橋"], county_baoshan_second_reservoir: ["", ""], county_beipu_cold_spring: [], county_wuzhishan: ["灶君堂"], county_wuzhi_guanyin_temple: ["五指山觀音寺"]}
    assert {short(m): names(worlds[m]) for m in told} == {short(m): sorted(n) for m, n in told.items()}
    dam = worlds[county_baoshan_second_reservoir]
    assert not county_baoshan_second_reservoir.replaces(dam.features[2])  # the road bridge over the spillway stays


def test_far_models_of_the_towns_are_light(worlds):
    for module in TOWNS:
        world = worlds[module]
        far = module.build_far(world.frame, world.ground, world.features)
        assert 100 < far.triangles < 0.3 * world.mesh.triangles
        assert np.allclose(far.bounds()[1][:2], world.mesh.bounds()[1][:2], atol=25)


# ---------------------------------------------------------------- the four large places

def test_doors_of_the_old_houses_of_beipu_can_be_reached(worlds):
    world = worlds[county_beipu]
    axes = county_beipu._axes(world.frame, world.features)
    for name, x, y0, y1, rise in (("temple", 1.7, -13.5, 0.6, 1.2), ("villa", 0.0, -8.0, -0.2, 0.4), ("mansion", 0.0, -8.0, 0.4, 0.0), ("office", 0.0, -6.0, 0.4, 0.1)):
        way = axes[name].world([(x, y0, 0), (x, y1, 0)])[:, :2]
        step = climbs(world, way, float(world.ground(*way[-1])) + 1.9)
        assert abs(step).max() <= STEP, name
        assert step.sum() == pytest.approx(rise, abs=0.1), name


def test_station_of_neiwan_stands_a_flight_of_stairs_above_the_street(worlds):
    world = worlds[county_neiwan]
    front = county_neiwan._places(world.frame, world.features)["station"].placed(H.Mesh(), 0.0)
    way = front.world([(-0.8, -13.0, 0), (-0.8, 11.0, 0)])[:, :2]
    step = climbs(world, way, float(world.ground(*way[0])) + county_neiwan.RISE + 1.9)
    assert abs(step).max() <= STEP and step.sum() == pytest.approx(county_neiwan.RISE, abs=0.15)
    square = front.world([(x, y, 0) for x in (-8, 0, 8) for y in (-11.5, -10.2)])
    assert np.ptp(world.ground(square[:, 0], square[:, 1])) < 0.35


def test_maitreya_is_72_metres_high_with_its_base(worlds):
    world = worlds[county_maitreya]
    bronze = corners(world.mesh, colour=county_maitreya.SKIN).reshape(-1, 3)
    bronze = bronze[np.hypot(*bronze[:, :2].T) < 40]
    foot = float(world.ground(-22.0, 8.0))
    assert bronze[:, 2].max() - foot == pytest.approx(72, abs=1.2)
    robe = corners(world.mesh, colour=county_maitreya.ROBE).reshape(-1, 3)
    robe = robe[np.hypot(*robe[:, :2].T) < 40]
    assert robe[:, 2].min() - foot == pytest.approx(county_maitreya.BASE, abs=1.5)
    assert 25 < np.hypot(*np.ptp(np.r_[robe, bronze][:, :2], 0)) < 50


def test_gate_of_the_maitreya_is_open(worlds):
    world = worlds[county_maitreya]
    gate = county_maitreya._parts(world.frame, world.features)["gate"].placed(H.Mesh(), 0.0)
    way = gate.world([(0, -13, 0), (0, 16, 0)])[:, :2]
    assert abs(climbs(world, way, float(world.ground(*way[-1])) + 2.3)).max() <= STEP


def test_porch_of_zhudong_station_is_six_steps_above_the_square(worlds):
    world = worlds[county_zhudong_station]
    front = county_zhudong_station._place(world.frame, world.features).placed(H.Mesh(), 0.0)
    best = min((climbs(world, front.world([(x, -12, 0), (x, 0.4, 0)])[:, :2], float(world.ground(*front.world([(x, 3, 0)])[0, :2])) + 1.9) for x in (-4.0, -2.0, 0.0, 2.0, 4.0)), key=lambda s: abs(s).max())
    assert abs(best).max() <= STEP and best.sum() == pytest.approx(county_zhudong_station.RISE, abs=0.12)


def test_lane_between_the_houses_of_xiao_rusong_is_open(worlds):
    world = worlds[county_xiao_rusong]
    lane = county_xiao_rusong._origin(world.frame).placed(H.Mesh(), 0.0)
    best = min(abs(climbs(world, lane.world([(x, -6, 0), (x, 44, 0)])[:, :2], float(world.ground(*lane.world([(x, 20, 0)])[0, :2])) + 2.1, 0.2)).max() for x in (4.8, 5.6))
    assert best <= STEP


def test_halls_of_itri_get_the_heights_of_the_survey(worlds):
    world = worlds[county_itri]
    told = {f["tags"]["name"]: f["tags"].get("height") for f in world.features}
    assert told == {"51館": None, "52館": None, "53館": None, "77館": "17.0", "64館": "17.4", "89館": None}  # the last one stands elsewhere
    assert names(world) == ["51館", "52館", "53館"]
    alone = [item("building", "yes", rect(0, 0, 10, 10), name="77館")]
    county_itri.amend(alone)
    assert alone[0]["tags"] == {"name": "77館"}
    garden = float(world.ground(*np.array(county_itri.GARDEN[:2])))
    assert county_itri._level(world.frame, world.ground) - garden == pytest.approx(county_itri.SUNK, abs=0.6)


# ---------------------------------------------------------------- bridges

def test_bridges_have_the_length_of_the_map_and_can_be_walked(worlds):
    spans = [(county_ximaopu_bridge, county_ximaopu_bridge.ENDS, 112), (county_neiwan, county_neiwan.BRIDGE[1], 153), (county_panlong_bridge, county_panlong_bridge.ENDS, 137)]
    spans += [(county_baoshan_bridges, ends, length) for (ends, *_), length in zip(county_baoshan_bridges.BRIDGES.values(), (160, 86))]
    for module, ends, length in spans:
        world, (a, b) = worlds[module], np.array(at(module, ends))
        assert np.hypot(*(b - a)) == pytest.approx(length, abs=3)
        away = (b - a) / np.hypot(*(b - a)) * 2.5
        assert abs(climbs(world, [a - away, a, b, b + away], between(world, a, b), 0.5)).max() <= STEP


def test_bridge_of_ximaopu_keeps_clear_of_the_lake(worlds):
    deck = corners(worlds[county_ximaopu_bridge].mesh, solid=True)
    a, b = np.array(at(county_ximaopu_bridge, county_ximaopu_bridge.ENDS))
    middle = deck[np.hypot(*(deck.mean(1)[:, :2] - (a + b) / 2).T) < 6]
    assert middle[..., 2].min() > county_ximaopu_bridge.WATER + 4


# ---------------------------------------------------------------- hills and lakes

def test_station_of_love_is_reached_by_its_stairs(worlds):
    world = worlds[county_hexing_station]
    module = county_hexing_station
    middle = module._spot(world.frame)
    way = middle + np.array([(-36.0, -12.8), (-33.0, -11.0), (-30.0, -6.0), (-30.2, -3.0)])
    assert abs(climbs(world, way, float(world.ground(*middle)) + 2.1)).max() <= STEP
    letters = corners(world.mesh, colour=module.SIGN)
    assert len(letters) > 100


def test_second_reservoir_fills_to_150_metres_and_its_intake_stands_in_the_lake(worlds):
    world = worlds[county_baoshan_second_reservoir]
    module = county_baoshan_second_reservoir
    v = corners(world.mesh, solid=True).reshape(-1, 3)
    tower = v[np.hypot(*(v[:, :2] - module.TOWER).T) < 9]
    assert tower[:, 2].min() < 121 and 158 < tower[:, 2].max() < 170
    a, b = np.array(module.SHORE), np.array(module.TOWER)
    assert np.hypot(*(b - a)) == pytest.approx(170, abs=3)  # 172 m on the map, whose tower stands 4 m north of the one in the survey
    step = climbs(world, [a, a + (b - a) * 0.9], 156.5, 0.5)
    assert abs(step).max() <= STEP
    edge = v[(np.hypot(*(v[:, :2] - (-62.0, -157.0)).T) < 24)]
    assert np.isclose(edge[:, 2], module.FULL, atol=0.35).any()


def test_water_falls_between_two_rocks_into_a_pool(worlds):
    world = worlds[county_fengxiang_waterfall]
    module = county_fengxiang_waterfall
    rock = corners(world.mesh, "rock")
    mid = rock.mean(1)
    side = (mid[:, :2] - module.BRINK) @ np.array([-module.AHEAD[1], module.AHEAD[0]])
    face = mid[(np.hypot(*(mid[:, :2] - module.BRINK).T) < 14)]
    assert np.ptp(face[:, 2]) > 10
    assert (side > module.WATER).any() and (side < -module.WATER).any()
    assert len(corners(world.mesh, "rock", solid=True)) == len(rock)
    pool = next(f for f in world.features if f["type"] == "water" and f["tags"].get("landmark") == module.KEY)
    assert np.ptp(np.array(pool["points"])[:, 0]) == pytest.approx(14.5, abs=1) and float(pool["tags"]["worldgen:level"]) == module.POOL


def test_pagoda_of_guanyin_has_seven_storeys_and_22_metres(worlds):
    world = worlds[county_wuzhi_guanyin_temple]
    module = county_wuzhi_guanyin_temple
    v = corners(world.mesh).reshape(-1, 3)
    tower = v[np.hypot(*(v[:, :2] - module._tower(world.frame)).T) < 5]
    assert tower[:, 2].max() - float(world.ground(*module._tower(world.frame))) == pytest.approx(module.PAGODA_HEIGHT, abs=0.8)


def test_steps_lead_to_the_temples_of_wuzhishan(worlds):
    world = worlds[county_wuzhishan]
    for place, y0, y1 in ((county_wuzhishan.HEARTH, -9.0, 0.5), (county_wuzhishan.JADE, -9.0, 0.5), (county_wuzhishan.PANGU, -13.0, -4.0)):
        way = county_wuzhishan._plot(world.frame, place).placed(H.Mesh(), 0.0).world([(1.2, y0, 0), (1.2, y1, 0)])[:, :2]
        assert abs(climbs(world, way, float(world.ground(*way[-1])) + 2.3)).max() <= STEP


def test_both_bridges_of_the_cold_spring_are_drawn_once(worlds):
    world = worlds[county_beipu_cold_spring]
    module = county_beipu_cold_spring
    o = module._o(world.frame)
    for line in (module.ARCH, module.CABLES):
        assert module.replaces(item("highway", "footway", o + np.array(line), "line", bridge="yes"))
    assert not module.replaces(item("highway", "footway", o + np.array(module.ARCH), "line"))
    assert not module.replaces(item("highway", "secondary", o + np.array(module.ARCH), "line", bridge="yes"))
