"""The coast, the south and the science park of Hsinchu on small made-up maps: right features, right sizes, nothing in the air, ways open."""

import copy
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import (TREES, nanliao_harbour, nanliao_incinerator, science_park_fabs, science_park_headquarters, science_park_lake, science_park_light_source,
                                xiangshan_campuses, xiangshan_crab_boardwalk, xiangshan_fishing_harbour, xiangshan_grassland, xiangshan_harp_bridge, xiangshan_heaven_temple,
                                xiangshan_station, xiangshan_wind_turbines)
from worldgen.landmarks import _coast as C

STEP = 0.4  # the highest step that a walker climbs


def item(kind, type_, points, shape="area", **tags):
    points = [[float(v) for v in p] for p in points]
    return {"kind": kind, "type": type_, "shape": shape, "points": points, "tags": {k.replace("__", ":"): v for k, v in tags.items()}}


def rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d), (x, y)]


def made(module, features, height, half=512):
    """Run a module as the package does: tags first, then the ground, then the model."""
    frame, grid = LocalFrame(*module.POSITION), Grid(half, 2.0)
    near = np.asarray(height(*np.meshgrid(grid.x(), grid.y())), np.float32)
    ground = lambda x, y: terrain.sample(near, grid, x, y)
    if hasattr(module, "amend"):
        module.amend(features)
    if hasattr(module, "site"):
        near = terrain.level_sites(near, grid, module.site(frame, ground, features))
    return SimpleNamespace(module=module, frame=frame, features=features, ground=ground, mesh=module.build(frame, ground, features))


def corners(mesh, surface=None, colour=None, solid=None):
    """Triangles as an array (n, 3, 3), of one surface or colour if given."""
    picked = [v.reshape(-1, 3, 3) for (s, c, hard), parts in mesh.groups.items() if (surface is None or s == surface) and (colour is None or np.allclose(c, colour, atol=2e-3)) and (solid is None or hard == solid)
              for v, _, _ in parts]
    return np.concatenate(picked) if picked else np.empty((0, 3, 3))


def loose(mesh, ground, water=-99.0):
    """Middles of pieces that touch neither the ground nor, by way of other pieces, anything that does. Boats rest on the water."""
    t = corners(mesh)
    spots, at = np.unique(np.round(t.reshape(-1, 3), 2), axis=0, return_inverse=True)
    at = at.reshape(-1, 3)
    link = coo_matrix((np.ones(len(at) * 2), (np.r_[at[:, 0], at[:, 1]], np.r_[at[:, 1], at[:, 2]])), (len(spots), len(spots)))
    count, piece = connected_components(link, directed=False)
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, piece, spots)
    np.maximum.at(high, piece, spots)
    stands = np.zeros(count, bool)
    np.logical_or.at(stands, piece, spots[:, 2] <= np.maximum(ground(spots[:, 0], spots[:, 1]), water) + 0.15)
    a, b = STRtree(boxes := [box(*l[:2] - 0.12, *h[:2] + 0.12) for l, h in zip(low, high)]).query(boxes)
    meet = (low[a, 2] < high[b, 2] + 0.12) & (low[b, 2] < high[a, 2] + 0.12)
    _, group = connected_components(coo_matrix((np.ones(meet.sum()), (a[meet], b[meet])), (count, count)), directed=False)
    held = np.zeros(group.max() + 1, bool)
    np.logical_or.at(held, group, stands)
    return np.round((low + high)[~held[group]] / 2, 1).tolist()


def surface(t, ground, x, y):
    """Height of the highest thing to stand on at every spot."""
    z = np.asarray(ground(x, y), float).copy()
    e, h = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    det = e[:, 0] * h[:, 1] - e[:, 1] * h[:, 0]
    t, e, h, det = (v[abs(det) > 1e-9] for v in (t, e, h, det))
    for k, (px, py) in enumerate(zip(x, y)):
        near = (t[..., 0].min(1) <= px) & (t[..., 0].max(1) >= px) & (t[..., 1].min(1) <= py) & (t[..., 1].max(1) >= py)
        dx, dy = px - t[near, 0, 0], py - t[near, 0, 1]
        i, j = (dx * h[near, 1] - dy * h[near, 0]) / det[near], (e[near, 0] * dy - e[near, 1] * dx) / det[near]
        on = (i >= -1e-6) & (j >= -1e-6) & (i + j <= 1 + 1e-6)
        z[k] = max([z[k], *(t[near, 0, 2] + i * e[near, 2] + j * h[near, 2])[on]])
    return z


def same_after_second_amend(world):
    again = copy.deepcopy(world.features)
    world.module.amend(again)
    return again == world.features


def names(world):
    return sorted(f["tags"].get("name", "") for f in world.features if world.module.replaces(f))


# ---------------------------------------------------------------- Nanliao

SHORE = 400.0


def shore(x, y):
    """Sea in the west, land at 3.5 m, a dyke of 6.5 m in the north and a beach behind it."""
    land = np.where(x < 0, -4.0, 3.5)
    return np.where(y > SHORE, 0.5, np.where(y > SHORE - 40, 6.5, land))


@pytest.fixture(scope="module")
def harbour():
    walls = [(-420, SHORE + 20), (-400, SHORE), (200, SHORE)]
    return made(nanliao_harbour, [
        item("natural", "water", rect(0, 0, 260, 160), name="新竹漁港"),
        item("man_made", "pier", [(130, 0), (130, 50)], "line"),
        item("man_made", "groyne", walls, "line"),
        item("tourism", "attraction", [(-400, SHORE)], "point", name="魚鱗天梯"),
        item("building", "yes", rect(300, 20, 40, 100), name="竹風漁市"),
        item("building", "yes", rect(60, 200, 60, 30), name="波光市集"),
        item("building", "yes", rect(200, 200, 40, 30), name="南寮旅遊服務中心"),
        item("tourism", "artwork", [(20, 200)], "point", name="許願鐘樓"),
        item("building", "yes", rect(18, 199, 5, 3)),
        item("building", "yes", rect(20, 250, 6, 6), man_made="tower"),
        item("building", "yes", rect(-900, -900, 6, 6), man_made="tower"),
        item("building", "yes", rect(270, 170, 12, 9)),
    ], shore)


def test_harbour_replaces_only_its_own_buildings(harbour):
    assert names(harbour) == sorted(["竹風漁市", "波光市集", "南寮旅遊服務中心", "許願鐘樓", nanliao_harbour.PAVILION])
    assert same_after_second_amend(harbour)
    assert harbour.features[-1]["tags"]["building:levels"] == "1" and "name" not in harbour.features[-2]["tags"]


def test_quay_is_level_with_the_land_and_deep_water_reaches_the_wall(harbour):
    ground = harbour.ground
    assert ground(np.array([20.0, 130, 240]), np.array([-8.0, -8, -8])) == pytest.approx(3.5, abs=0.05)
    assert ground(np.array([20.0, 100, 258]), np.array([1.0, 1, 80])) == pytest.approx(C.BED, abs=0.05)
    quay = corners(harbour.mesh, "concrete", C.CONCRETE)
    assert quay[..., 2].min() < C.BED
    top = quay[(np.ptp(quay[..., 2], 1) < 0.01) & (quay[..., 2].min(1) > 3) & (quay[..., 1].max(1) < 170)]
    assert len(top) and abs(top[..., 2] - 3.5).max() < STEP


def test_sea_stair_is_300_metres_long_and_climbs_in_low_steps(harbour):
    stones = corners(harbour.mesh, "stone")
    stones = stones[stones[..., 1].min(1) > SHORE - 2]
    assert np.ptp(stones[..., 0]) == pytest.approx(300, abs=1)
    solid = corners(harbour.mesh, solid=True)
    for x in (-350.3, -238.9, -121.7):
        y = np.arange(SHORE + 45, SHORE - 12, -0.1)
        climb = np.diff(surface(solid, harbour.ground, np.full(len(y), x), y))
        assert climb.max() <= STEP and climb.sum() > 5


def test_stair_keeps_its_height_when_the_models_are_built_again(harbour):
    quay, stair = nanliao_harbour._kept["quay"], nanliao_harbour._kept["stair"]
    nanliao_harbour.site(harbour.frame, harbour.ground, harbour.features)
    assert nanliao_harbour._kept["quay"] == pytest.approx(quay, abs=0.02) and nanliao_harbour._kept["stair"] == pytest.approx(stair, abs=0.02)


def test_open_market_is_as_high_as_the_map_says(harbour):
    roof = corners(harbour.mesh, "painted_metal", nanliao_harbour.SAND, solid=True)
    assert roof[..., 2].max() - 3.5 == pytest.approx(7.0, abs=0.1)


def test_nothing_of_the_harbour_hangs_in_the_air(harbour):
    assert loose(harbour.mesh, harbour.ground, water=0.0) == []
    assert harbour.mesh.triangles < 400_000


def test_start_lies_on_the_promenade_and_looks_out_to_sea():
    (lat, lon), (far_lat, _) = nanliao_harbour.VIEW
    assert far_lat > lat and abs(LocalFrame(*nanliao_harbour.POSITION).to_local(lat, lon)[0]) < 600


def test_chimney_of_the_incinerator_is_67_metres_high():
    works = made(nanliao_incinerator, [
        item("landuse", "industrial", rect(-150, -150, 300, 300), name=nanliao_incinerator.NAME), item("man_made", "chimney", [(-60, 0)], "point"),
        item("building", "industrial", rect(0, -40, 90, 80)), item("building", "industrial", rect(400, 0, 90, 80))], lambda x, y: 6.0 + 0.01 * x)
    assert names(works) == [nanliao_incinerator.WALLS] and same_after_second_amend(works)
    v = corners(works.mesh).reshape(-1, 3)
    stack = v[np.hypot(v[:, 0] + 60, v[:, 1]) < 3]
    assert stack[:, 2].max() - float(works.ground(-60, 0)) == pytest.approx(67, abs=0.5)
    assert loose(works.mesh, works.ground) == []


# ---------------------------------------------------------------- Xiangshan

def test_harp_bridge_clears_the_road_and_its_stairs_can_be_climbed():
    line = [(-30, 0), (30, 0)]
    world = made(xiangshan_harp_bridge, [
        item("highway", "footway", line, "line", name="豎琴橋", bridge="yes"), item("highway", "steps", [(-30, 30), (-30, 0)], "line"),
        item("highway", "steps", [(30, -30), (30, 0)], "line"), item("highway", "steps", [(200, 0), (200, 30)], "line")], lambda x, y: 4.0 + 0 * x)
    assert names(world) == ["豎琴橋", "豎琴橋階梯", "豎琴橋階梯"] and same_after_second_amend(world)
    t = corners(world.mesh, solid=True)
    over = t[(abs(t[..., 0]) < 24).all(1)]
    assert over[..., 2].min() - 4.0 > 4.6  # room for a lorry
    assert np.ptp(corners(world.mesh, "painted_metal", C.PALE)[..., 0]) == pytest.approx(60, abs=1)
    steps = corners(world.mesh, "concrete", C.PALE)
    level = np.unique(np.round(steps[(np.ptp(steps[..., 2], 1) < 1e-6), 0, 2], 3))
    tops = level[level > 4.05]
    assert np.diff(tops).max() < STEP and tops[0] - 4.0 < STEP
    assert loose(world.mesh, world.ground) == []


def test_turbines_stand_where_the_map_has_them_and_only_inside_the_scene():
    module = xiangshan_wind_turbines
    small = made(module, [], lambda x, y: 3.0 + 0.001 * y + 0.001 * x)
    assert small.mesh.triangles == 548 * 2  # two of the six within 500 m
    top = small.mesh.bounds()[1][2]
    assert module.HUB + 0.5 * module.BLADE < top < module.HUB + module.BLADE + 5
    spots = [small.frame.to_local(*p) for p in module.TOWERS]
    assert min(np.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(spots) for b in spots[:i]) > 2 * module.BLADE
    assert max(np.hypot(*s) for s in spots) + module.BLADE < module.REACH  # or a whole region would cut the row short
    assert loose(small.mesh, small.ground) == []


def test_boardwalk_starts_at_the_path_and_stays_above_the_mud():
    mud = lambda x, y: np.where(x > 60, 4.0, 0.6)
    world = made(xiangshan_crab_boardwalk, [
        item("highway", "footway", [(70, 0), (-80, 0)], "line", name="賞蟹步道", bridge="yes"), item("highway", "footway", [(-20, 0), (-20, 60)], "line", name="賞蟹步道", bridge="yes"),
        item("highway", "footway", [(70, 0), (120, 0)], "line", name="賞蟹步道")], mud)
    assert len(names(world)) == 2
    deck = corners(world.mesh, "wood", xiangshan_crab_boardwalk.PLANK, solid=True)
    top = deck[np.ptp(deck[..., 2], 1) < 0.5].reshape(-1, 3)
    start = top[(top[:, 0] > 69) & (abs(top[:, 1]) < 1.4)]
    assert abs(start[:, 2].max() - 4.0) < STEP
    out = top[top[:, 0] < 40]
    assert out[:, 2].min() > 0.6 + 0.8
    assert loose(world.mesh, world.ground) == []


def test_station_has_the_size_of_the_map_and_a_low_threshold():
    module = xiangshan_station
    world = made(module, [item("building", "train_station", rect(-3.85, -10.8, 7.7, 21.6), name="香山車站"), item("building", "yes", rect(100, 0, 9, 9), name="香山")], lambda x, y: 6.0 + 0.02 * x)
    assert names(world) == ["香山車站"]
    hall = corners(world.mesh, "roof_metal", module.SLATE)
    hall = hall[(abs(hall[..., 0]) < 7).all(1)]  # without the roofs of the platforms
    assert np.ptp(hall[..., 1]) == pytest.approx(module.LENGTH, abs=2) and np.ptp(hall[..., 0]) == pytest.approx(module.WIDTH, abs=2.5)
    floor = float(world.ground(0, 0))
    assert corners(world.mesh, "roof_tiles", module.TILES)[..., 2].max() - floor == pytest.approx(module.RIDGE, abs=0.8)
    slab = corners(world.mesh, "stone", C.CONCRETE)
    assert 0 < slab[..., 2].max() - floor < STEP


def test_slides_always_fall_and_never_too_steeply():
    module = xiangshan_grassland
    hill = lambda x, y: 60 + 0.35 * y + 1.5 * np.sin(y / 5)
    world = made(module, [item("tourism", "attraction", [(4, 30)], "point", name=module.SLIDE), item("highway", "steps", [(0, 40), (0, -20)], "line"),
                          item("highway", "footway", [(-90, 0), (90, 0)], "line", name="櫻花大道")], hill)
    p = C.along([(3, 40), (3, -20)], 1.0)
    assert 500 < world.mesh.triangles < 20_000
    slope = np.diff(module._profile(world.ground, p)) / np.hypot(*np.diff(p, axis=0).T)
    assert slope.max() < 0 and slope.min() > -module.STEEPEST - 0.2
    assert loose(world.mesh, world.ground) == []
    trees = module.trees(world.frame, world.features)
    assert len(trees) > 20 and {t["species"] for t in trees} == {"cherry"}


def test_campus_storeys_only_on_the_campus():
    hostel = lambda x, **tags: item("building", "dormitory", rect(x, 0, 40, 15), name="學生宿舍", **tags)
    world = made(xiangshan_campuses, [item("amenity", "university", rect(-200, -200, 400, 400), name="玄奘大學"), hostel(0), hostel(60, building__levels="9"), hostel(800),
                                      item("building", "university", rect(0, 60, 60, 30), name="圖書資訊大樓")], lambda x, y: 90.0 + 0 * x)
    assert [f["tags"].get("building:levels") for f in world.features[1:4]] == ["6", "9", None]
    assert same_after_second_amend(world) and names(world) == []
    assert 0 < world.mesh.triangles < 50_000 and world.mesh.bounds()[1][2] < 90 + 7 * 3.3  # the name fits on the wall


def test_small_harbour_has_quays_and_white_sheds():
    world = made(xiangshan_fishing_harbour, [item("natural", "water", rect(0, 0, 200, 90), name="海山漁港"), item("building", "yes", rect(20, 110, 30, 12)), item("building", "yes", rect(800, 110, 30, 12))], shore)
    assert "building:levels" in world.features[1]["tags"] and "building:levels" not in world.features[2]["tags"]
    assert same_after_second_amend(world) and names(world) == []
    assert float(world.ground(100, 1)) == pytest.approx(C.BED, abs=0.05) and float(world.ground(100, -8)) == pytest.approx(3.5, abs=0.05)
    assert loose(world.mesh, world.ground, water=0.0) == []


def test_temple_leaves_the_halls_of_others_alone():
    module = xiangshan_heaven_temple
    world = made(module, [item("amenity", "place_of_worship", rect(-40, -40, 80, 80), name=module.NAME), item("building", "temple", rect(-20, -30, 26, 9), name="三川殿"),
                          item("building", "temple", rect(-16, 10, 20, 16), name="靈霄寶殿(正殿)"), item("building", "temple", rect(-32, -15, 6, 20)), item("building", "temple", rect(500, 0, 26, 9), name="三川殿")],
                 lambda x, y: 20.0 + 0.01 * x)
    assert len(names(world)) == 3 and not module.replaces(world.features[-1]) and same_after_second_amend(world)
    base = corners(world.mesh, "stone", C.PALE)
    flat = np.unique(np.round(base[np.ptp(base[..., 2], 1) < 1e-6][:, 0, 2], 2))
    assert flat[flat > 20.3].size == 0 or np.diff(flat[flat < 21]).max() < STEP
    assert 30 < world.mesh.bounds()[1][2] < 36  # the main hall of about 12 m with its ridge
    assert loose(world.mesh, world.ground) == []


# ---------------------------------------------------------------- science park

@pytest.fixture(scope="module")
def park():
    return made(science_park_fabs, [
        item("landuse", "industrial", rect(-400, -400, 500, 800), name="新竹科學園區"), item("landuse", "industrial", rect(110, -400, 200, 800), name="TSMC Fab 20"),
        item("building", "factory", rect(-300, 0, 120, 80), name="台積電八廠"), item("building", "factory", rect(130, 0, 150, 200), name="P1"),
        item("building", "factory", rect(400, 0, 60, 60), name="P1"), item("building", "office", rect(-300, 200, 60, 40), building__levels="12", building__colour="#aabbcc"),
        item("building", "industrial", rect(-300, 300, 60, 40)), item("building", "industrial", rect(400, 300, 60, 40)), item("building", "house", rect(-100, 300, 10, 10))], lambda x, y: 90 + 0.01 * x + 0.01 * y)


def test_plants_are_those_of_the_park(park):
    assert names(park) == ["P1", "台積電八廠"] and same_after_second_amend(park)
    tags = [f["tags"] for f in park.features]
    assert tags[5]["building:levels"] == "12" and tags[5]["building:colour"] == "#aabbcc"  # what the map knows stays
    assert 3 <= int(tags[6]["building:levels"]) <= 6 and tags[6]["roof:shape"] == "flat"
    assert "building:levels" not in tags[7] and "building:levels" not in tags[8]


def test_plants_have_the_listed_heights_and_stand_in_the_slope(park):
    white = corners(park.mesh, "painted_metal", science_park_fabs.S.SHELL, solid=True)
    fab = white[(white[..., 0] > 120).all(1)]
    floor, low = C.floor_of(park.ground, Polygon(rect(130, 0, 150, 200)))
    assert fab[..., 2].max() == pytest.approx(floor + science_park_fabs.PLANTS["P1"] + 1.3, abs=0.2) and fab[..., 2].min() < low
    assert loose(park.mesh, park.ground) == []


def test_headquarters_have_their_storeys():
    module = science_park_headquarters
    world = made(module, [item("building", "factory", rect(-100, -200, 120, 160), name=module.MAIN), item("building", "yes", rect(-60, 0, 50, 40), name=module.MUSEUM),
                          item("building", "industrial", rect(100, 100, 120, 40), name=module.RESEARCH), item("building", "office", rect(-300, 100, 90, 50), name=module.CHIPS),
                          item("building", "office", rect(-300, -200, 50, 20), name=module.OFFICE), item("building", "office", rect(300, 300, 50, 20), name="聯發科技E棟")], lambda x, y: 95.0 + 0 * x)
    assert names(world) == sorted([module.MAIN, module.MUSEUM, module.RESEARCH, module.CHIPS, module.OFFICE])
    v = corners(world.mesh).reshape(-1, 3)
    tall = lambda x, y, w, d: v[(v[:, 0] > x) & (v[:, 0] < x + w) & (v[:, 1] > y) & (v[:, 1] < y + d), 2].max() - 95
    assert 10 * 4.1 < tall(100, 100, 120, 40) < 10 * 4.6 + 8  # ten storeys and the machinery on the roof
    assert 7 * 3.6 < tall(-300, 100, 90, 50) < 7 * 4.1 + 8
    assert tall(-60, 0, 50, 40) < 14
    assert loose(world.mesh, world.ground) == []


def test_light_source_is_a_ring_around_an_open_court():
    module = science_park_light_source
    circle = lambda r: [(r * np.cos(q), r * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 49)]
    ring = item("building", "industrial", circle(103), name=module.RING)
    ring["holes"] = [circle(63)]
    world = made(module, [ring, item("building:part", "office", rect(80, -30, 30, 60), name="行光大樓"), item("building", "industrial", [(x, y - 250) for x, y in circle(40)], name=module.OLD)], lambda x, y: 100.0 + 0 * x)
    assert len(names(world)) == 3
    v = corners(world.mesh)
    middle = v.mean(1)
    assert (np.hypot(middle[:, 0], middle[:, 1]) > 60).all()  # nothing stands in the court
    assert 2 * np.pi * 63 < 518.4 < 2 * np.pi * 103  # the storage ring fits into the hall
    assert loose(world.mesh, world.ground) == []


def test_causeway_in_the_lake_is_dry_and_level():
    module = science_park_lake
    pond = Polygon(rect(-100, -60, 200, 120)).difference(LineString([(-100, 0), (30, 0)]).buffer(4, cap_style="flat")).difference(Point(30, 0).buffer(20))
    lake = item("natural", "water", pond.exterior.coords, name="靜心湖")
    dug = Polygon(rect(-100, -60, 200, 120))
    bowl = lambda x, y: np.where((abs(x) < 100) & (abs(y) < 60) & (np.hypot(x - 30, y) > 20), 75.0, 78.0)
    world = made(module, [lake, item("amenity", "shelter", [(30, 0)], "point")], bowl)
    way = world.ground(np.linspace(-95, 30, 30), np.zeros(30))
    assert way == pytest.approx(78.0, abs=0.1) and dug.area > pond.area
    assert float(world.ground(0, 30)) == pytest.approx(75.0)
    trees = module.trees(world.frame, world.features)
    assert {t["species"] for t in trees} <= set(TREES) and 0 < len(trees) < 2000
    assert loose(world.mesh, world.ground) == []
