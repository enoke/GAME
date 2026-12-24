"""The landmarks in the centre of Hsinchu: right features, sizes that agree with map and sources, nothing in the air, ways open on foot.

The parts are tried on made-up shapes. The landmarks need the outlines of the real map, so they are only tried where the scene has been built.
The buildings and the temples have files of their own, which use the helpers from here.
"""

import copy
import importlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pytest
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely import STRtree
from shapely import box as boxes
from shapely.geometry import Polygon, box

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import _hsinchu_parts as H
from worldgen.landmarks import hsinchu_towers
from worldgen.mesh import Mesh

SCENE = Path(__file__).parent.parent / "data/scenes/新竹市中心"
STEP, HEAD = 0.42, 1.8  # the highest step that a walker climbs, and the room that he needs


def item(kind, type_, points, shape="area", **tags):
    return {"kind": kind, "type": type_, "shape": shape, "points": [list(map(float, p)) for p in points], "tags": {k.replace("__", ":"): v for k, v in tags.items()}}


def rect(x, y, w, d):
    return [(x, y), (x + w, y), (x + w, y + d), (x, y + d), (x, y)]


def level(x, y):
    return np.full(np.shape(x), 20.0)


def corners(mesh, solid=None):
    """Triangles as an array (n, 3, 3)."""
    return np.concatenate([v.reshape(-1, 3, 3) for (_, _, hard), parts in mesh.groups.items() if solid is None or hard == solid for v, _, _ in parts])


def volume(mesh):
    t = corners(mesh)
    return float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6)


def loose(mesh, ground):
    """Middles of pieces that touch neither the ground nor, by way of other pieces, anything that does."""
    t = corners(mesh)
    whole = np.round((t - t.min((0, 1))) * 100).astype(np.int64).reshape(-1, 3)  # one number for every centimetre of the box
    _, first, at = np.unique(whole @ [1 << 42, 1 << 21, 1], return_index=True, return_inverse=True)
    spots, at = t.reshape(-1, 3)[first], at.reshape(-1, 3)
    link = coo_matrix((np.ones(len(at) * 2), (np.r_[at[:, 0], at[:, 1]], np.r_[at[:, 1], at[:, 2]])), (len(spots), len(spots)))
    count, piece = connected_components(link, directed=False)
    low, high = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(low, piece, spots)
    np.maximum.at(high, piece, spots)
    stands = np.zeros(count, bool)
    np.logical_or.at(stands, piece, spots[:, 2] <= ground(spots[:, 0], spots[:, 1]) + 0.15)
    around = boxes(*low[:, :2].T - 0.15, *high[:, :2].T + 0.15)
    a, b = STRtree(around).query(around)
    meet = (low[a, 2] < high[b, 2] + 0.15) & (low[b, 2] < high[a, 2] + 0.15)
    _, group = connected_components(coo_matrix((np.ones(meet.sum()), (a[meet], b[meet])), (count, count)), directed=False)
    held = np.zeros(group.max() + 1, bool)
    np.logical_or.at(held, group, stands)
    return np.round((low + high)[~held[group]] / 2, 1).tolist()


class Walker:
    """Goes straight from point to point over the ground and the solid parts of a model, and says where he gets stuck."""

    def __init__(self, mesh, ground):
        self.ground, self.all = ground, corners(mesh, solid=True)
        self.tree = STRtree(boxes(*self.all[:, :, :2].min(1).T, *self.all[:, :, :2].max(1).T))

    def near(self, x, y, reach=0.01):
        return self.all[self.tree.query(box(x - reach, y - reach, x + reach, y + reach))]

    def heights(self, x, y):
        """Heights at which an upright line through (x, y) meets the model."""
        t = self.near(x, y)
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(d) > 1e-9
        a, b, c, d = a[ok], b[ok], c[ok], d[ok]
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d
        v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
        inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)  # nothing may fall through a seam
        return (u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2])[inside]

    def crosses(self, start, end):
        t = self.near(*(start + end)[:2] / 2, 1.0)
        way = end - start
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        h = np.cross(way, e2)
        a = (e1 * h).sum(1)
        f = 1 / np.where(np.abs(a) > 1e-12, a, np.inf)
        s = start - t[:, 0]
        u = f * (s * h).sum(1)
        q = np.cross(s, e1)
        v, k = f * (q @ way), f * (e2 * q).sum(1)
        return bool(((np.abs(a) > 1e-12) & (u >= 0) & (v >= 0) & (u + v <= 1) & (k > 0) & (k < 1)).any())

    def go(self, points, z=None, stride=0.25):
        p = np.asarray(points, float)
        here = np.array([*p[0], 0.0])
        for a, b in zip(p, p[1:]):
            n = max(1, int(np.ceil(np.hypot(*(b - a)) / stride)))
            for k in range(1 if z is not None else 0, n + 1):
                x, y = a + (b - a) * k / n
                found = np.append(self.heights(x, y), float(self.ground(np.array([x]), np.array([y]))[0]))
                if z is None:
                    z = found[-1]
                    z = max([h for h in found if h <= z + STEP], default=z)
                    here = np.array([x, y, z])
                    continue
                steps = found[found <= z + STEP]
                assert len(steps) and steps.max() > z - 1.0, f"no floor at {x:.1f}, {y:.1f} beside height {z:.2f}"
                new = float(steps.max())
                over = found[(found > new + 0.02) & (found < new + HEAD)]
                assert not len(over), f"head or foot hits something at {x:.1f}, {y:.1f}, height {over.min() - new:.2f} above the floor {new:.2f}"
                there = np.array([x, y, new])
                for up in (0.6, 1.2):
                    assert not self.crosses(np.r_[here[:2], max(z, new) + up], np.r_[there[:2], max(z, new) + up]), f"a wall stands at {x:.1f}, {y:.1f}, {up} above the floor {new:.2f}"
                here, z = there, new
        return z


# --- parts -----------------------------------------------------------------------------------------------------

def test_axes_of_a_building_and_of_its_sides():
    m = H.Placed(Mesh(), 100, 50, 7, 90.0)  # looks east: its right side, seen from the front, is the north
    assert np.allclose(m.world([(2, 0, 0), (0, 3, 1)]), [(100, 52, 7), (97, 50, 8)])
    assert np.allclose(m.local(100, 52), [(2, 0)])
    right = m.side(4, 0, 270.0)  # runs inward along the right wall and looks to the right
    assert np.allclose(m.world(right.world([(5, -1, 0)])), [(95, 55, 7)])


def test_plot_takes_the_side_that_looks_the_right_way():
    p = H.plot(rect(10, 20, 30, 8), 170.0)
    assert (p.x, p.y, p.heading, p.width, p.depth) == pytest.approx((25, 20, 180, 30, 8))


@pytest.mark.parametrize("draw, size", [
    (lambda m: H.block(m, 0, 2, 0, 3, 0, 4, "stone", (1, 1, 1), bottom=True), 24.0),
    (lambda m: H.lane(m, [(0, 1), (5, 1), (9, 1)], [(0, 0), (5, 0), (9, 0)], 0.0, 2.0, "stone", (1, 1, 1)), 18.0),
    (lambda m: H.band(m, [0, 5, 9], [0, 0, 0], 0.0, 1.0, 0.0, 2.0, "stone", (1, 1, 1)), 18.0),
    (lambda m: H.ribbon(m, [(0, 0, 0), (4, 0, 0)], 0.0, 1.0, 0.5, "stone", (1, 1, 1)), 4.0),
])
def test_bodies_are_closed_and_look_outward(draw, size):
    m = Mesh()
    draw(m)
    assert volume(m) == pytest.approx(size)


def temple_map():
    houses = [item("building", "temple", rect(-6, 0, 12, 7), name="三川殿"), item("building", "temple", rect(-6, 15, 12, 10)), item("building", "temple", rect(-6, 7, 3, 8)), item("building", "house", rect(-20, 0, 8, 8)), item("building", "temple", rect(500, 0, 12, 7), name="三川殿")]
    return LocalFrame(24.8, 120.97), houses


def test_temple_from_a_made_up_map_can_be_walked_through():
    frame, houses = temple_map()
    temple = H.Precinct((24.8, 120.97), 180.0, "三川殿", [(0, 3), (0, 20), (-4.5, 11)], (-6.5, 6.5, -6, 25.5))
    pads = temple.site(frame, level, houses)
    assert [temple.claim.holds(f) for f in houses] == [True, True, True, False, False]
    assert [p["height"] for p in pads] == [20.0, 19.0]
    mesh = Mesh()
    m = temple.begin(mesh, frame, level, houses)
    temple.hall(m, temple.box(0, 3), up=0.15, back="open", name="天后宮", stepped=0.3)
    temple.hall(m, temple.box(0, 20), up=0.3, front="open", altar=True)
    H.corridor(m, temple.box(-4.5, 11), 3.4, 1.0)
    walker = Walker(mesh, level)
    assert walker.go([(0, -9), (0, -3), (0, 11), (0, 19)]) == pytest.approx(20.06 + 0.3, abs=0.02)
    with pytest.raises(AssertionError):
        walker.go([(-9, 20), (0, 20)])  # the gable wall is closed
    assert loose(mesh, level) == []


def test_tags_of_ordinary_houses_are_filled_in_once_and_only_in_the_centre():
    houses = [item("building", "yes", rect(0, 0, 9, 9), name="東門市場"), item("building", "yes", rect(90, 0, 9, 9), name="新竹市議會", building__levels="2"),
              item("building", "yes", rect(30, 0, 9, 9), name="地球村美日語"), item("building", "yes", rect(60, 0, 9, 9), name="府後停車場"), item("building", "yes", rect(9000, 0, 9, 9), name="東門市場")]
    hsinchu_towers.amend(houses)
    once = copy.deepcopy(houses)
    hsinchu_towers.amend(houses)
    assert houses == once
    assert [f["tags"].get("building:levels") for f in houses] == ["3", "2", None, None, None]
    assert [f["tags"].get("location") for f in houses] == [None, None, None, "underground", None]


# --- the real places, shared with the tests of the buildings and of the temples --------------------------------

@lru_cache(None)
def scene():
    """Axes, ground and map of the built scene. This ground has already been levelled for the landmarks."""
    if not (SCENE / "features.json").exists():
        pytest.skip("the scene 新竹市中心 has not been built")
    grid = Grid(2048, 2.0)
    near = np.fromfile(SCENE / "near.r32", "<f4").reshape(grid.size, grid.size)
    return LocalFrame(24.8035, 120.97), lambda x, y: terrain.sample(near, grid, x, y), json.loads((SCENE / "features.json").read_text("utf8"))


@lru_cache(None)
def landmark(name):
    """The module, its model, and somebody who can walk through it."""
    module = importlib.import_module(f"worldgen.landmarks.hsinchu_{name}")
    module.site(*scene())
    mesh = module.build(*scene())
    return module, mesh, Walker(mesh, scene()[1])


def check(name, replaced, unnamed=0, trees=0, reach=250):
    """What holds for every landmark: it takes the right features off the map, stands on the ground and is not too heavy."""
    module, mesh, _ = landmark(name)
    frame, ground, features = scene()
    gone = [f for f in features if module.replaces(f)]
    assert sorted(f["tags"]["name"] for f in gone if "name" in f["tags"]) == sorted(replaced)
    assert sum("name" not in f["tags"] for f in gone) == unnamed
    assert loose(mesh, ground) == []
    assert mesh.triangles < 150_000
    rows = module.trees(frame, features) if hasattr(module, "trees") else []
    assert len(rows) == trees
    at = frame.to_local(*module.POSITION)
    assert np.hypot(*(corners(mesh)[:, 0, :2] - at).T).max() < reach


def flat(plot):
    return plot.placed(Mesh(), 0.0)


def walk(name, axes, points):
    """Way on foot through the axes of a building; returns how high it ends above the ground at its start."""
    points = np.asarray(points, float) if axes is None else axes.world([(*p, 0) for p in points])[:, :2]
    start = float(scene()[1](points[:1, 0], points[:1, 1])[0])
    return landmark(name)[2].go(points) - start


# --- the moat, the parks and the shopping centre ---------------------------------------------------------------

def test_moat_and_its_bridges():
    check("moat", ["府院橋", "土城橋", "府後橋", "成功橋", "大同橋"], unnamed=14, trees=148, reach=750)
    plan = landmark("moat")[0].layout(*scene()[::2])
    for name, a, b in plan["roads"]:
        along = (b - a) / np.hypot(*(b - a)) * 6.0
        assert abs(walk("moat", None, [a - along, b + along])) < 1.0, name  # from the road before it to the road behind it


def test_park_with_lake_bridge_museum_and_teahouse():
    check("park", ["玻璃工藝博物館", "九曲橋"], trees=74)
    park, features = landmark("park")[0], scene()[2]
    assert abs(walk("park", None, park._bridge_line(features).coords)) < 0.6
    assert walk("park", flat(park._museum(features)), [(9, -12), (9, 0.5)]) > 0.1
    assert walk("park", flat(park._teahouse(features)), [(11, -0.9), (5, -0.9), (5, -3.5), (-10, -3.5)]) < 1.0


def test_stairs_up_the_eighteen_peaks():
    check("eighteen_peaks", ["獅子亭"])
    way, _, _ = landmark("eighteen_peaks")[0]._plan(*scene()[::2])
    assert walk("eighteen_peaks", None, H.stations(way, 60)[3:]) == pytest.approx(53, abs=3)


def test_gate_of_the_zoo():
    check("zoo", [])
    assert walk("zoo", landmark("zoo")[0]._axes(scene()[0]), [(6.3, -14), (6.3, 3.5), (6.3, 8)]) < 0.3


def test_big_city_opens_to_its_court():
    check("big_city", ["球形建築", "Big City 巨城購物中心"], trees=6)
    plan = landmark("big_city")[0].Plan(scene()[2])
    middle = plan.gap[len(plan.gap) // 2]
    walk("big_city", None, [plan.at(d)[middle] for d in (-10, 10, 44)])
    assert plan.radius * 2 == pytest.approx(27, abs=1)
