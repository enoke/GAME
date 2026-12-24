"""Read cloud-optimised GeoTIFFs into a local grid without downloading them whole."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
import rasterio.windows
from rasterio.enums import Resampling
from rasterio.errors import RasterioIOError
from rasterio.vrt import WarpedVRT

from ..geo import Grid, LocalFrame

# Copies of parts of remote files, by address. Used while a region is built, square by square.
local: dict[str, str] = {}

GDAL_ENV = dict(
    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
    CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",
    GDAL_HTTP_MULTIPLEX="YES",
    GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
    GDAL_HTTP_TIMEOUT="30",
    GDAL_HTTP_MAX_RETRY="3",
    GDAL_HTTP_RETRY_DELAY="2",
    GDAL_NUM_THREADS="4",
)


def _overview_level(source, spacing: float) -> int | None:
    """The smallest stored copy that is still finer than the grid. Reading it is much quicker."""
    metres = source.res[1] * (111320 if source.crs.is_geographic else 1)
    fitting = [i for i, factor in enumerate(source.overviews(1)) if metres * factor <= spacing * 1.01]
    return fitting[-1] if fitting else None


def _read_one(url: str, frame: LocalFrame, grid: Grid, bands, resampling, missing_ok: bool):
    with rasterio.Env(**GDAL_ENV):
        try:
            path = local.get(url) or f"/vsicurl/{url}"
            source = rasterio.open(path)
            level = _overview_level(source, grid.spacing)
            if level is not None:
                source.close()
                source = rasterio.open(path, OVERVIEW_LEVEL=level)
        except RasterioIOError as error:
            if missing_ok and ("404" in str(error) or "does not exist" in str(error)):
                return None
            raise
        with source, WarpedVRT(
            source, crs=frame.crs, transform=grid.transform, width=grid.size, height=grid.size,
            resampling=resampling, src_nodata=source.nodata, nodata=-32768.0, dtype="float32",
        ) as view:
            return view.read(bands)


def read(urls: list[str], frame: LocalFrame, grid: Grid, *, bands=(1,), resampling=Resampling.bilinear,
         missing_ok: bool = True, valid=lambda block: block > -32768) -> np.ndarray:
    """Merge the tiles. The result has shape (bands, size, size), NaN where no tile has data."""
    result = np.full((len(bands), grid.size, grid.size), np.nan, np.float32)
    with ThreadPoolExecutor(4) as pool:
        blocks = pool.map(lambda url: _read_one(url, frame, grid, list(bands), resampling, missing_ok), urls)
        for block in blocks:
            if block is not None:
                block = np.where(valid(block), block, np.nan)
                result = np.where(np.isnan(result), block, result)
    return result


def copy(url: str, bounds, path: Path) -> bool:
    """Save the part of a remote file inside west, south, east, north. False where the file does not exist."""
    if path.exists():
        return True
    with rasterio.Env(**GDAL_ENV):
        try:
            source = rasterio.open(f"/vsicurl/{url}")
        except RasterioIOError as error:
            if "404" in str(error) or "does not exist" in str(error):
                return False
            raise
        with source:
            part = rasterio.windows.from_bounds(*bounds, transform=source.transform)
            left, top = max(0, int(part.col_off)), max(0, int(part.row_off))
            right, bottom = min(source.width, int(part.col_off + part.width) + 2), min(source.height, int(part.row_off + part.height) + 2)
            if right <= left or bottom <= top:
                return False
            part = rasterio.windows.Window(left, top, right - left, bottom - top)
            # Strips in parallel, because one long read uses a single connection.
            step = 1024
            rows = list(range(top, bottom, step))

            def strip(row: int) -> np.ndarray:
                with rasterio.Env(**GDAL_ENV), rasterio.open(f"/vsicurl/{url}") as again:
                    return again.read(window=rasterio.windows.Window(part.col_off, row, part.width, min(step, bottom - row)))

            with ThreadPoolExecutor(6) as pool:
                data = np.concatenate(list(pool.map(strip, rows)), 1)
            profile = {"driver": "GTiff", "width": data.shape[2], "height": data.shape[1], "count": data.shape[0], "dtype": data.dtype, "crs": source.crs, "nodata": source.nodata,
                       "transform": source.window_transform(part), "tiled": True, "blockxsize": 256, "blockysize": 256, "compress": "deflate", "zlevel": 1}
            path.parent.mkdir(parents=True, exist_ok=True)
            partial = path.with_name(path.name + ".partial")
            with rasterio.open(partial, "w", **profile) as target:
                target.write(data)
            partial.replace(path)
    return True
