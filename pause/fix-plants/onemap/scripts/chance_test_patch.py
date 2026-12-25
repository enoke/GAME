"""chance_test_patch.py ROOT: adds the test of two neighbours that plant the same trees."""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tests/test_planting.py"; t = p.read_text("utf-8")
if "test_neighbours_plant_the_same_trees" not in t:
    t = t.rstrip("\n") + '''


def test_neighbours_plant_the_same_trees():
    """Two squares of a region that overlap see one wood, with the same trees in it, down to the bushes."""
    def grown(east, known):
        grid = Grid(SIDE, 2.0, (east, 0.0))
        x, y = np.meshgrid(grid.x() + east, grid.y())
        share = np.zeros((len(MATERIALS), SIDE, SIDE), np.float32)
        share[INDEX["forest"]] = np.sin(x / 40) * np.sin(y / 55) > -0.2
        share[INDEX["grass"]] = 1 - share[INDEX["forest"]]
        light = np.dstack([np.full(x.shape, v, np.float32) for v in (0.03, 0.06, 0.03, 0.30)])
        leaves = share[INDEX["forest"]] * (9 + 4 * np.sin(x / 9) * np.sin(y / 11)).astype(np.float32) if known else None
        trees = planting.scatter((5 + 0.01 * x).astype(np.float32), grid, share, np.where(share[INDEX["forest"]] > 0, lc.TREE, lc.GRASS).astype(np.uint8), light, [], np.zeros(x.shape, bool), 24.8, lon=121.0, leaves=leaves)
        rows = np.column_stack([trees["x"] + east, trees["y"], trees["kind"], trees["height"], trees["turn"]])
        return rows[(np.abs(rows[:, 0] - 32) < SIDE - 100) & (np.abs(rows[:, 1]) < SIDE - 60)]

    for known in (True, False):
        one, two = (rows[np.lexsort(rows.T[:2])] for rows in (grown(0.0, known), grown(64.0, known)))
        assert len(one) > 300 and one.shape == two.shape and np.abs(one - two).max() < 1e-3
'''
    p.write_text(t, "utf-8", newline="\n"); print("added")
