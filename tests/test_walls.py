"""What makes houses and vehicles look real: light at their foot, traces of rain, bricks, houses of the country."""
import json
import struct

import numpy as np
import pytest
from shapely.geometry import Polygon

from worldgen import weathering
from worldgen.compose import cottages, vehicles
from worldgen.mesh import Mesh


def corners(path) -> dict:
    """All corners of a GLB by surface: place, colour with the share of the sky, second texture coordinates."""
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    about, blob = json.loads(data[20:20 + size]), data[28 + size:]
    kinds = {5126: ("<f4", 4), 5121: ("u1", 1), 5123: ("<u2", 2)}

    def read(index: int) -> np.ndarray:
        a = about["accessors"][index]
        v = about["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        kind, wide = kinds[a["componentType"]]
        step = v.get("byteStride", n * wide)
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        rows = np.frombuffer(blob, np.uint8, step * (a["count"] - 1) + n * wide, start)
        rows = np.lib.stride_tricks.as_strided(rows, (a["count"], n * wide), (step, 1))
        return np.ascontiguousarray(rows).view(kind).reshape(-1, n).astype(float)

    found = {}
    for mesh in about["meshes"]:
        for part in mesh["primitives"]:
            name = about["materials"][part["material"]]["name"]
            has = part["attributes"]
            rows = np.hstack([read(has["POSITION"]), read(has["COLOR_0"]), read(has["TEXCOORD_1"]) if "TEXCOORD_1" in has else np.zeros((about["accessors"][has["POSITION"]]["count"], 2))])
            found[name] = np.vstack([found[name], rows]) if name in found else rows
    return found


def test_little_sky_is_seen_under_a_roof_and_rain_knows_the_edge_of_the_wall(tmp_path):
    mesh = Mesh()
    # boxes stand on the height that is given
    mesh.box((0, 0, 2.6), (16, 16, 0.2), "concrete")  # a roof on nothing, over a floor
    mesh.box((0, 0, 0.0), (6, 6, 0.1), "stone")
    mesh.box((60, 0, 0.0), (6, 6, 0.1), "marble")  # a floor in the open
    mesh.box((120, 0, 0.0), (6, 6, 10.0), "brick")
    mesh.write(tmp_path / "a.glb", ground=lambda x, y: np.zeros(np.shape(x)))
    found = corners(tmp_path / "a.glb")
    top = lambda rows: rows[rows[:, 1] > 0.04]
    assert top(found["stone"])[:, 6].mean() < 0.7 * top(found["marble"])[:, 6].mean()
    wall = found["brick"]
    assert np.allclose(wall[:, 7] - 64, wall[:, 1], atol=0.05)  # height above the ground
    foot = wall[:, 1] < 0.1
    assert wall[foot, 8].max() == pytest.approx(10, abs=0.5) and wall[~foot, 8].min() < 0.1  # distance below the edge


def test_traces_of_weather_repeat_without_a_seam():
    sheet = weathering.field(np.random.default_rng(1), 128, 1.4)
    inner = np.abs(np.diff(sheet, axis=0)).mean()
    assert np.abs(sheet[0] - sheet[-1]).mean() < 1.5 * inner and np.abs(sheet[:, 0] - sheet[:, -1]).mean() < 1.5 * inner
    assert sheet.min() == 0 and sheet.max() == 1


def test_bricks_are_flat_with_thin_joints_that_lie_back():
    colour, normal, number = weathering.bricks(512)
    joint = number == 0
    assert 0.1 < joint.mean() < 0.3
    assert colour[..., 3][joint].mean() < 0.6 * colour[..., 3][~joint].mean()
    assert np.median(normal[..., 2][~joint]) > 0.98
    assert len(np.unique(np.round(number[~joint], 3))) > 200


@pytest.mark.parametrize("place, name", [((63.53, -19.51), "iceland"), ((46.6, 8.0), "alpine"), ((24.8, 121.0), "taiwan"), ((35.5, 138.7), "japan"), ((41.9, 12.5), "south"), ((55.7, 37.6), "russia"), ((51.5, -0.1), "europe")])
def test_houses_follow_the_country(place, name):
    assert cottages.look_of(*place) == name


def facing(mesh: Mesh, surface: str) -> np.ndarray:
    return np.concatenate([part[1][::3] for key, parts in mesh.groups.items() if key[0] == surface for part in parts])


@pytest.mark.parametrize("shape", [[(0, 0), (14, 0), (14, 8), (0, 8)], [(0, 0), (14, 0), (14, 8), (9, 8), (9, 13), (4, 13), (4, 8), (0, 8)]])
@pytest.mark.parametrize("turn", [0.0, 0.7, 2.2])
def test_a_house_has_a_roof_that_looks_up_and_walls_with_windows(shape, turn):
    p = np.array(shape, float) @ np.array([[np.cos(turn), np.sin(turn)], [-np.sin(turn), np.cos(turn)]])
    mesh = Mesh()
    assert cottages.build(mesh, Polygon(p), 2.0, 1.0, 1, "iceland", 5, roof=("roof_metal", (0.2, 0.05, 0.04)), walls=("wood", (0.3, 0.3, 0.3)))
    sheets = np.concatenate([part[0] for key, parts in mesh.groups.items() if key[0] == "roof_metal" for part in parts]).reshape(-1, 3, 3)
    area = np.cross(sheets[:, 1] - sheets[:, 0], sheets[:, 2] - sheets[:, 0])[:, 2] / 2
    assert area[area > 0].sum() > Polygon(p).area and area[area < 0].sum() > -0.08 * Polygon(p).area  # only the underside of the ridge caps
    assert len(facing(mesh, "glass")) >= 8
    low, high = mesh.bounds()
    assert low[2] <= 1.0 and 5 < high[2] < 13


def test_other_shapes_are_left_to_the_simple_builder():
    round_house = Polygon([(9 * np.cos(a), 9 * np.sin(a)) for a in np.linspace(0, 6.2, 24)])
    assert not cottages.build(Mesh(), round_house, 0, -1, 1, "europe", 1)


def test_vehicles_have_the_size_of_real_ones():
    for make, long in ((vehicles.sedan, 4.6), (vehicles.hatch, 4.0), (vehicles.suv, 4.45), (vehicles.van, 4.4), (vehicles.truck, 4.7), (vehicles.scooter, 1.88)):
        near, far = make(), make(coarse=True)
        low, high = near.bounds()
        assert high[0] - low[0] == pytest.approx(long, abs=0.12), make.__name__
        assert low[2] == pytest.approx(0, abs=0.03)
        assert far.triangles < 0.45 * near.triangles
