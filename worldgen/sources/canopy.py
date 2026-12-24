"""How high the trees stand, nearly metre by metre, from a map of the whole world that was worked out from satellite pictures."""

from __future__ import annotations

import math
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.errors import RasterioIOError
from rasterio.windows import Window, from_bounds

from .. import cache
from ..geo import Grid, LocalFrame
from . import raster

MAP = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{}.tif"
ZOOM = 9  # of the squares it is stored in
CREDIT = {"source": "High Resolution Canopy Height Maps v1", "license": "CC BY 4.0", "url": "https://registry.opendata.aws/dataforgood-fb-forests/",
          "credit": "Meta and World Resources Institute (WRI), 2023: High Resolution Canopy Height Maps, imagery © 2016 Maxar, Tolan et al."}
RADIUS = 6378137.0


def _mercator(lon: float, lat: float) -> tuple[float, float]:
    return math.radians(lon) * RADIUS, RADIUS * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _square(lon: float, lat: float) -> tuple[int, int]:
    x, y = _mercator(lon, lat)
    side = 2 * math.pi * RADIUS / 2**ZOOM
    return int(x / side + 2 ** (ZOOM - 1)), int(2 ** (ZOOM - 1) - y / side)


def squares(bounds) -> list[str]:
    """Names of the files that cover west, south, east, north."""
    west, south, east, north = bounds
    (left, bottom), (right, top) = _square(west, south), _square(east, north)
    digit = lambda x, y, k: str((x >> k & 1) + 2 * (y >> k & 1))
    return ["".join(digit(x, y, k) for k in range(ZOOM - 1, -1, -1)) for y in range(top, bottom + 1) for x in range(left, right + 1)]


def copy(name: str, bounds, path: Path) -> bool:
    """Save the part of a file inside the bounds. It is stored row by row, so reading a few long parts at a time is quickest. False where only sea is."""
    if path.exists():
        return True
    west, south, east, north = bounds
    with rasterio.Env(**raster.GDAL_ENV):
        try:
            source = rasterio.open("/vsicurl/" + MAP.format(name))
        except RasterioIOError as error:
            if "404" in str(error) or "403" in str(error) or "does not exist" in str(error):
                return False
            raise
        with source:
            part = from_bounds(*_mercator(west, south), *_mercator(east, north), transform=source.transform)
            left, top = max(0, int(part.col_off)), max(0, int(part.row_off))
            wide, high = min(source.width, int(part.col_off + part.width) + 2) - left, min(source.height, int(part.row_off + part.height) + 2) - top
            if wide <= 0 or high <= 0:
                return False
            step = 256
            rows = [range(first, min(first + 1024, high), step) for first in range(0, high, 1024)]
            profile = {"driver": "GTiff", "width": wide, "height": high, "count": 1, "dtype": "uint8", "crs": source.crs, "transform": source.window_transform(Window(left, top, wide, high)),
                       "tiled": True, "blockxsize": 256, "blockysize": 256, "compress": "deflate"}

        def fetch(part: range) -> list[np.ndarray]:
            with rasterio.Env(**raster.GDAL_ENV), rasterio.open("/vsicurl/" + MAP.format(name)) as again:
                return [again.read(1, window=Window(left, top + row, wide, min(step, high - row))) for row in part]

        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(path.name + ".partial")
        with rasterio.open(partial, "w", **profile) as target, ThreadPoolExecutor(5) as pool:
            for part, blocks in zip(rows, pool.map(fetch, rows)):
                for row, block in zip(part, blocks):
                    target.write(block, 1, window=Window(0, row, wide, len(block)))
        partial.replace(path)
    return True


def heights(frame: LocalFrame, grid: Grid, kept: Path | None = None) -> np.ndarray:
    """Height of the leaves above the ground in metres, 0 where no tree stands, NaN where nothing is known. kept: folder with copies for a whole region."""
    bounds = frame.bounds(grid.half + 40)
    names = squares(bounds)

    def read() -> np.ndarray:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            files = {}
            for name in names:
                path = (kept or Path(folder)) / f"canopy_{name}.tif"
                if path.exists() if kept else copy(name, bounds, path):
                    files[MAP.format(name)] = str(path)
            raster.local.update(files)
            try:
                return raster.read(list(files), frame, grid, valid=lambda block: (block >= 0) & (block < 100))[0]
            finally:
                for url in files:
                    raster.local.pop(url, None)

    def build() -> np.ndarray:  # quarters of a metre in one byte
        found = read()
        return np.where(np.isfinite(found), np.clip(np.rint(found * 4), 0, 254), 255).astype(np.uint8)

    kept_as = cache.array("canopy", [names, frame.lat, frame.lon, grid.size, grid.spacing, 2], build)
    return np.where(kept_as == 255, np.nan, kept_as / 4).astype(np.float32)
