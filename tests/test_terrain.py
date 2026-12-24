import numpy as np
import pytest

from worldgen import cache
from worldgen.compose import terrain
from worldgen.compose.package import slug
from worldgen.config import FAR_SIZE, FAR_SPACING, NEAR_SIZE, NEAR_SPACING
from worldgen.geo import Grid, LocalFrame
from worldgen.sources.elevation import copernicus_tiles, despike, polar_tiles
from worldgen.sources.geocode import parse_position


@pytest.mark.parametrize("lat,lon", [(63.5321, -19.5114), (24.143, 121.272), (-33.9, 18.4), (0.0, 179.99)])
def test_local_frame_is_metric_and_reversible(lat, lon):
    frame = LocalFrame(lat, lon)
    assert frame.to_local(lat, lon) == pytest.approx((0, 0), abs=1e-6)
    for x, y in [(2000, -1500), (-30000, 30000)]:
        back = frame.to_local(*frame.to_latlon(x, y))
        assert back == pytest.approx((x, y), abs=0.01)
    # One arc minute of latitude is about 1852 m.
    assert frame.to_local(lat + 1 / 60, lon)[1] == pytest.approx(1852, abs=12)


def test_grid_row_zero_is_north():
    grid = Grid(5, 10.0)
    assert grid.x().tolist() == [-20, -10, 0, 10, 20] and grid.y().tolist() == [20, 10, 0, -10, -20]
    assert grid.index(10, 20) == (0, 3)
    # Pixel centres of the raster transform fall on the vertices.
    assert grid.transform * (0.5, 0.5) == (-20, 20)


def test_tile_names():
    assert copernicus_tiles((-19.6, 63.5, -19.4, 63.6)) == ["Copernicus_DSM_COG_10_N63_00_W020_00_DEM"]
    assert len(copernicus_tiles((-0.1, -0.1, 0.1, 0.1))) == 4
    assert copernicus_tiles((179.9, 10.1, 180.1, 10.2))[1].endswith("W180_00_DEM")
    assert polar_tiles((121.2, 24.1, 121.3, 24.2)) == []


def test_edges_meet_the_backdrop():
    near_grid, far_grid = Grid(256, 2.0), Grid(33, 60.0)
    rng = np.random.default_rng(1)
    far = rng.uniform(0, 100, (33, 33)).astype(np.float32)
    near = np.full((256, 256), 500, np.float32)
    out = terrain.blend_edges(near, near_grid, far, far_grid, 60)
    for row, col in [(0, 0), (0, 128), (255, 40), (90, 0), (17, 255)]:
        assert out[row, col] == pytest.approx(float(terrain.sample(far, far_grid, near_grid.x()[col], near_grid.y()[row])), abs=1e-3)
    assert out[128, 128] == 500


def test_despike_keeps_cliffs():
    height = np.zeros((40, 40), np.float32)
    height[:, 20:] = 60
    height[10, 5] = 80
    out = despike(height, 12)
    assert out[10, 5] == 0 and np.array_equal(out[:, 20:], height[:, 20:])


def test_spawn_is_flat_and_faces_the_focus():
    grid = Grid(512, 2.0)
    gx, gy = np.meshgrid(grid.x(), grid.y())
    height = np.where(gy > 0, 60 + gy * 0.1, 10).astype(np.float32)
    spawn = terrain.find_spawn(height, grid)
    assert spawn["y"] < -10 and spawn["height"] == pytest.approx(10)
    bearing = np.degrees(np.arctan2(-spawn["x"], -spawn["y"])) % 360
    assert spawn["heading"] == pytest.approx(bearing)


def test_positions_and_names():
    assert parse_position("24.143, 121.272") == (24.143, 121.272)
    assert parse_position("-33.9 18.4") == (-33.9, 18.4)
    assert parse_position("Skógafoss") is None
    with pytest.raises(ValueError):
        parse_position("99, 10")
    assert slug("Skógafoss") == "skogafoss" and slug("合歡山") == "合歡山" and slug("../a/b") == "a_b"


def test_cache_drops_oldest_first(tmp_path):
    import os
    for i in range(4):
        path = tmp_path / f"f{i}"
        path.write_bytes(b"x" * 100)
        os.utime(path, (i, i))
    assert cache.prune(250, tmp_path) == 200
    assert sorted(p.name for p in tmp_path.iterdir()) == ["f2", "f3"]
    for name in ("map.json", "grid.npy"):  # the answer of a server outlives grids that are newer
        (tmp_path / name).write_bytes(b"x" * 100)
    os.utime(tmp_path / "map.json", (0, 0))
    assert cache.prune(300, tmp_path) == 100 and (tmp_path / "map.json").exists() and not (tmp_path / "grid.npy").exists()
