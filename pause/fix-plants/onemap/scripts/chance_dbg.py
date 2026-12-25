import sys; sys.path[:0]=[".","tests"]
import numpy as np, inspect, test_planting as T
from scipy.spatial import cKDTree
src = inspect.getsource(T.test_neighbours_plant_the_same_trees).split("    for known in")[0]
src = src.replace("def test_neighbours_plant_the_same_trees():", "def make():") + "    return grown\n"
exec(src, T.__dict__); g = T.__dict__["make"]()
for known in (True, False):
    a, b = g(0.0, known), g(64.0, known); d, i = cKDTree(b[:, :2]).query(a[:, :2]); print(known, len(a), len(b), "same place", (d < 1e-3).mean(), "same kind", (a[:, 2] == b[i, 2])[d < 1e-3].mean(), "height", np.abs(a[:, 3] - b[i, 3])[d < 1e-3].max())
    bad = a[d > 1e-3]; print(np.round(bad[:12], 2), np.unique(bad[:, 2], return_counts=True))
