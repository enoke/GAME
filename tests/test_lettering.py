import numpy as np

from worldgen import lettering
from worldgen.mesh import Mesh


def test_letters_read_from_left_to_right_and_face_outwards():
    mesh = Mesh()
    lettering.write(mesh, "L", (10.0, 20.0, 3.0), 180, 2.0, depth=0.1, font="latin")  # faces south, so the reader looks north
    low, high = mesh.bounds()
    assert 1.2 < high[2] - low[2] < 2.2 and low[2] > 2.9
    assert np.isclose(low[1], 19.9) and np.isclose(high[1], 20.0)
    points = np.concatenate([p[0] for parts in mesh.groups.values() for p in parts])
    top = points[points[:, 2] > high[2] - 0.1]
    assert top[:, 0].mean() < 10.0  # the stem of an L is on the left, which is west here
    faces = points.reshape(-1, 3, 3)
    front = faces[np.isclose(faces[..., 1], 19.9).all(1)]
    normal = np.cross(front[:, 1] - front[:, 0], front[:, 2] - front[:, 0])
    assert len(front) and (normal[:, 1] < 0).all()


def test_chinese_and_vertical():
    mesh = Mesh()
    lettering.write(mesh, "清華", (0, 0, 10.0), 90, 1.0, vertical=True)
    low, high = mesh.bounds()
    assert high[2] - low[2] > 1.8 and high[1] - low[1] < 1.2 and mesh.triangles > 100
