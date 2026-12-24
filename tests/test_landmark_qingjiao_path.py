"""清交小徑: people can walk from the dormitories of 清華 to the road inside 交大 without a jump, a high step or a wall in the way."""

import copy
import json
from pathlib import Path

import numpy as np
import pytest
from shapely import STRtree, polygons
from shapely.geometry import Point

from worldgen.compose import terrain
from worldgen.geo import Grid, LocalFrame
from worldgen.landmarks import TREES
from worldgen.landmarks import qingjiao_path as path
from worldgen.landmarks.nthu import kit as K

SCENE = Path(__file__).parents[1] / "data" / "scenes" / "清華大學與交通大學"
STEP, RADIUS, TALL = 0.4, 0.35, 1.8  # highest step on a walked way, and the body of the player


class Walk:
    """Where feet can stand on the solid parts of models and on the terrain."""

    def __init__(self, ground, *meshes):
        self.ground = ground
        corners = np.concatenate([p[0] for m in meshes for (_, _, solid), parts in m.groups.items() if solid for p in parts]).reshape(-1, 3, 3)
        self.low, self.high = corners[..., 2].min(1), corners[..., 2].max(1)
        self.corners = corners
        normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        self.steep = normal[:, 2] / np.linalg.norm(normal, axis=1) < 0.61  # the player climbs up to 52 degrees
        self.tree = STRtree(polygons(corners[..., :2] + np.array([[0, 0], [1e-6, 0], [0, 1e-6]])))  # upright triangles have no area seen from above

    def floor(self, x: float, y: float, z: float) -> float:
        """The highest surface that is no more than a step above z."""
        best = float(self.ground(np.array([x]), np.array([y]))[0])
        for i in self.tree.query(Point(x, y), predicate="dwithin", distance=1e-4):  # also on the edge between two triangles
            a, b, c = self.corners[i]
            n = np.cross(b - a, c - a)
            if n[2] > 1e-6:
                height = a[2] - (n[0] * (x - a[0]) + n[1] * (y - a[1])) / n[2]
                if best < height <= z + 0.6:
                    best = float(height)
        return best

    def blocked(self, x: float, y: float, z: float) -> bool:
        """Whether something solid stands between the knees and the head."""
        near = self.tree.query(Point(x, y), predicate="dwithin", distance=RADIUS)
        near = near[self.steep[near]]
        return bool(np.any((self.low[near] < z + TALL) & (self.high[near] > z + 0.6)))

    def along(self, line, spacing: float = 0.25) -> tuple[np.ndarray, list]:
        fine = K.along(line, spacing)
        z, heights, walls = float(self.ground(*fine[:1].T)[0]), [], []
        for x, y in fine:
            z = self.floor(x, y, z)
            heights.append(z)
            if self.blocked(x, y, z):
                walls.append((round(x, 1), round(y, 1)))
        return np.array(heights), walls


@pytest.fixture(scope="module")
def world():
    if not (SCENE / "near.r32").exists():
        pytest.skip("the scene has not been built")
    scene = json.loads((SCENE / "scene.json").read_text("utf-8"))
    features = json.loads((SCENE / "features.json").read_text("utf-8"))
    frame, grid = LocalFrame(scene["lat"], scene["lon"]), Grid(2048, 2.0)
    height = np.fromfile(SCENE / "near.r32", "<f4").reshape(2048, 2048)
    ground = lambda x, y: terrain.sample(height, grid, np.asarray(x, float), np.asarray(y, float))
    path.amend(features)
    return frame, ground, features, path.build(frame, ground, features)


def test_the_way_joins_both_campuses(world):
    frame, ground, _, model = world
    heights, walls = Walk(ground, model).along(K.Campus(frame, ground).scene(np.vstack([path.WOOD, path.ROAD])))
    assert walls == []
    assert np.abs(np.diff(heights)).max() < STEP
    assert np.degrees(np.arctan(np.abs(heights[4:] - heights[:-4]).max())) < 40  # over one metre


@pytest.mark.parametrize("aside", [-0.55, 0.55])
def test_there_is_room_to_both_sides_on_the_bridge(world, aside):
    frame, ground, _, model = world
    length = path._bridge()[1]
    heights, walls = Walk(ground, model).along(K.Campus(frame, ground).scene([path._spot(0.4, aside), path._spot(length, aside)]))
    assert walls == [] and np.abs(np.diff(heights)).max() < STEP


def test_the_bridge_spans_a_gully(world):
    frame, ground, _, model = world
    m, middle = K.Campus(frame, ground), path._spot(path._bridge()[1] / 2, 0)
    assert Walk(ground, model).floor(*m.scene(middle), m.at(*path.BRIDGE[0])) - m.at(*middle) > 0.7


def test_the_western_way_is_open_too(world):
    frame, ground, _, model = world
    heights, walls = Walk(ground, model).along(K.Campus(frame, ground).scene(path.WESTERN))
    assert walls == [] and np.abs(np.diff(heights)).max() < STEP


def test_the_way_starts_and_ends_on_roads_of_the_map(world):
    frame, ground, features, _ = world
    m = K.Campus(frame, ground)
    roads = [K.LineString(m.points(f)) for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["type"] in ("service", "residential", "tertiary", "unclassified") and len(f["points"]) > 1]
    for end in (path.WOOD[0], path.ROAD[-1]):
        assert min(r.distance(Point(end)) for r in roads) < 3


def test_no_tree_stands_on_the_way(world):
    from worldgen.landmarks import nthu
    frame, ground, features, _ = world
    route = K.LineString(K.Campus(frame, ground).scene(np.vstack([path.WOOD, path.ROAD])))
    assert all(route.distance(Point(t["x"], t["y"])) > 1.2 for t in nthu.trees(frame, features) + path.trees(frame, features))


def way(x0, y0, x1, y1, type_="footway", **tags):
    return {"kind": "highway", "type": type_, "shape": "line", "points": [[x0, y0], [x1, y1]], "tags": tags}


def test_only_the_southern_piece_is_a_bridge_and_amend_is_steady():
    features = [way(108.6, 21.8, 107.3, 5.3, name="清交小徑", bridge="yes"), way(107.3, 5.3, 112.1, -12.0, name="交清小徑", bridge="yes"), way(108.6, 21.8, 146, 44, "service"), way(500, 0, 520, 0, name="別的橋", bridge="yes")]
    path.amend(features)
    assert [f["points"][0] for f in features if path.replaces(f)] == [[107.3, 5.3]]
    assert features[2]["type"] == "footway"
    again = copy.deepcopy(features)
    path.amend(again)
    assert again == features


def test_budget_and_trees(world):
    frame, _, features, model = world
    trees = path.trees(frame, features)
    assert 5_000 < model.triangles < 60_000
    assert 10 < len(trees) < 200 and {t["species"] for t in trees} <= set(TREES)
