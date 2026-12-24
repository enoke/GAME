import json
import struct

import numpy as np
import pytest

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
