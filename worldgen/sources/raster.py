"""Read cloud-optimised GeoTIFFs into a local grid without downloading them whole."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.errors import RasterioIOError
from rasterio.vrt import WarpedVRT

from ..geo import Grid, LocalFrame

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
            source = rasterio.open(f"/vsicurl/{url}")
            level = _overview_level(source, grid.spacing)
            if level is not None:
                source.close()
                source = rasterio.open(f"/vsicurl/{url}", OVERVIEW_LEVEL=level)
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
