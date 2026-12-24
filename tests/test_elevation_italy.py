import numpy as np
import pytest
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from worldgen import cache
from worldgen.geo import Grid, LocalFrame
from worldgen.sources import elevation, elevation_italy as italy

ROME = (41.8902, 12.4923)
GRID = Grid(256, 4.0)


def plane(x, y):
    return 50 + x * 0.02 + y * 0.01


@pytest.fixture
def frame(tmp_path, monkeypatch):
    """The service answers with a tilted plane that has a hole. The satellite sees the same plane."""
    monkeypatch.setattr(cache, "CACHE_DIR", tmp_path)
    frame = LocalFrame(*ROME)
    to_latlon = Transformer.from_crs(italy.CRS, "EPSG:4326", always_xy=True)
    to_local = Transformer.from_crs("EPSG:4326", frame.crs, always_xy=True)

    def download(box):
        west, south, east, north = box
        e, n = np.meshgrid(np.arange(west + 5, east, 10), np.arange(north - 5, south, -10))
        height = plane(*to_local.transform(*to_latlon.transform(e, n))).astype(np.float32)
        height[:8, :8] = -9999
        with MemoryFile() as memory:
            with memory.open(driver="GTiff", width=e.shape[1], height=e.shape[0], count=1, dtype="float32", crs=italy.CRS, transform=from_origin(west, north, 10, 10)) as out:
                out.write(height, 1)
            return memory.read()

    monkeypatch.setattr(italy, "_download", download)
    monkeypatch.setattr(elevation, "copernicus", lambda frame, grid: plane(*np.meshgrid(grid.x(), grid.y())).astype(np.float32))
    return frame


def test_plane_is_reproduced_on_the_local_grid(frame):
    height, resolution, name, credit = italy.read(frame, GRID)
    assert height.shape == (256, 256) and resolution == 10 and credit["license"] and name
    known = np.isfinite(height)
    assert 0.9 < known.mean() <= 1  # the hole stays a hole, it is not a depth of 9999 m
    assert np.abs(height - plane(*np.meshgrid(GRID.x(), GRID.y())))[known].max() < 0.3


def test_floating_ground_is_lowered_but_a_hill_is_kept():
    surface = np.full((200, 200), 20.0, np.float32)
    floating = surface + 8
    assert italy.settle(floating, surface, 10.0)[100, 100] == pytest.approx(21.5, abs=0.3)
    assert np.abs(italy.settle(surface - 5, surface, 10.0) - (surface - 5)).max() < 0.01


def test_covers_italy_only():
    assert italy.covers(*ROME) and not italy.covers(35.36, 138.73) and not italy.covers(48.2, 16.4)
