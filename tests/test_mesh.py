import json
import struct

import numpy as np
import pytest

from worldgen import shelter
from worldgen.mesh import Mesh


def outward(mesh):
    """Volume by the divergence theorem. Positive only when all faces of a closed body point outwards."""
    return sum(np.einsum("ij,ij->i", p[0].reshape(-1, 3, 3)[:, 0], np.cross(p[0].reshape(-1, 3, 3)[:, 1], p[0].reshape(-1, 3, 3)[:, 2])).sum() / 6 for parts in mesh.groups.values() for p in parts)


def test_bodies_are_closed_and_face_outwards():
    box, bar, ell, tube = Mesh(), Mesh(), Mesh(), Mesh()
    box.box((5, 5, 1), (2, 3, 4), "stone", heading=30)
    assert outward(box) == pytest.approx(24)
    bar.beam((0, 0, 0), (3, 4, 12), 0.5, 0.2, "painted_metal")
    assert outward(bar) == pytest.approx(1.3)
    ell.prism([(0, 0), (4, 0), (4, 1), (1, 1), (1, 4), (0, 4)], 0, 2, "brick", bottom=True)
    assert outward(ell) == pytest.approx(14)
    tube.lathe((0, 0, 0), [(0, 0), (1, 0), (1, 3), (0, 3)], "gold", segments=128)
    assert outward(tube) == pytest.approx(3 * np.pi, rel=0.01)


def test_file_is_valid_glb(tmp_path):
    mesh = Mesh()
    mesh.box((0, 0, 0), (1, 1, 1), "stone")
    mesh.box((3, 0, 0), (1, 1, 1), "glass", solid=False)
    mesh.write(tmp_path / "a.glb")
    data = (tmp_path / "a.glb").read_bytes()
    magic, version, size = struct.unpack("<4sII", data[:12])
    assert (magic, version, size) == (b"glTF", 2, len(data))
    length = struct.unpack("<I", data[12:16])[0]
    document = json.loads(data[20:20 + length])
    names = [n["name"] for n in document["nodes"]]
    assert sum(n.startswith("stone@") for n in names) >= 1 and sum(n.startswith("glass-pass@") for n in names) >= 1
    assert sum(document["accessors"][m["primitives"][0]["indices"]]["count"] for m in document["meshes"]) == mesh.triangles * 3
    with pytest.raises(ValueError):
        mesh.add([[0, 0, 0]], [[0, 0, 0]], "cheese")


def written(path) -> dict:
    data = path.read_bytes()
    return json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])


def test_thin_things_lie_apart_and_the_simple_model_has_none(tmp_path):
    mesh = Mesh()
    mesh.box((0, 0, 0), (12, 9, 10), "plaster")
    mesh.box((0, 6, 0), (0.8, 0.3, 0.56), "painted_metal", solid=False)  # an air conditioner
    mesh.beam((-6, -6, 1), (6, -7, 1), 0.05, 0.05, "painted_metal", solid=False)
    mesh.write(tmp_path / "near.glb", middle=(0, 0))
    mesh.write(tmp_path / "far.glb", middle=(0, 0), coarse=True)
    near, far = written(tmp_path / "near.glb"), written(tmp_path / "far.glb")
    kinds = lambda document: {n["name"].split("@")[0] for n in document["nodes"]}
    assert kinds(near) == {"plaster", "painted_metal-pass-fine", "painted_metal-pass-small"}
    assert kinds(far) == {"plaster"}
    places = [n["extras"]["middle"] for d in (near, far) for n in d["nodes"] if n["name"].startswith("plaster")]
    assert all(p == places[0] for p in places)  # both are shown and hidden at the same distance


def test_a_fence_of_wire_is_one_sheet_that_throws_no_shade(tmp_path):
    mesh = Mesh()
    mesh.box((0, 0, 0), (12, 9, 10), "plaster")
    mesh.write(tmp_path / "bare.glb", fine=0.4)
    mesh.quad((-20, -6, 0), (20, -6, 0), (20, -6, 4), (-20, -6, 4), "wire", (0.03, 0.1, 0.06), solid=False)
    mesh.write(tmp_path / "fenced.glb", fine=0.4)
    fenced = written(tmp_path / "fenced.glb")
    sheets = [n for n in fenced["nodes"] if n["name"].startswith("wire-pass-small@")]
    assert sum(fenced["accessors"][fenced["meshes"][n["mesh"]]["primitives"][0]["indices"]]["count"] for n in sheets) == 6
    counts = [sum(d["accessors"][m["primitives"][0]["indices"]]["count"] for m in d["meshes"]) for d in (written(tmp_path / "bare.glb"), fenced)]
    assert counts[1] == counts[0] + 6  # the wall behind it is not divided for a shadow


def test_shade_divides_large_walls_only_and_not_without_end():
    rng = np.random.default_rng(3)
    mesh = Mesh()
    mesh.box((0, 0, 0), (60, 40, 0.2), "stone")
    for x, y in rng.uniform(-25, 15, (40, 2)):
        mesh.box((x, y, 0.2), (3, 3, 6), "plaster")
        mesh.beam((x, y, 7), (x + 5, y, 7), 0.05, 0.05, "painted_metal")
    corner = np.concatenate([p[0] for parts in mesh.groups.values() for p in parts]).reshape(-1, 3, 3)
    normal = np.concatenate([p[1] for parts in mesh.groups.values() for p in parts]).reshape(-1, 3, 3)
    after, _ = shelter.bake(corner, normal, 0.4)
    bars = lambda c: (shelter.sizes(c) < 0.1).sum()
    assert len(corner) < len(after) <= len(corner) + 40_000 and bars(after) == bars(corner)
    area = lambda c: np.linalg.norm(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]), axis=1).sum()
    assert area(after) == pytest.approx(area(corner))
