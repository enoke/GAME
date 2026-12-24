"""Elevation from the finest free source that covers a place.

ArcticDEM and REMA hold 2 m heights above the ellipsoid. Copernicus holds 30 m
heights above sea level and covers all land, so it is the reference for both.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.errors import RasterioIOError
from rasterio.vrt import WarpedVRT
from scipy import ndimage

from .. import cache
from ..config import FAR_SIZE, FAR_SPACING, NEAR_SIZE, NEAR_SPACING
from ..geo import Grid, LocalFrame
from .http import request_json

PGC_STAC = "https://stac.pgc.umn.edu/api/v1/search"
COPERNICUS = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"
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


@dataclass
class Elevation:
    near: np.ndarray
    far: np.ndarray
    source: str
    resolution: float
    datum_shift: float
    filled: float
    credits: list[dict]


def copernicus_tiles(bounds) -> list[str]:
    west, south, east, north = bounds
    names = []
    for lat in range(math.floor(south), math.floor(north) + 1):
        for lon in range(math.floor(west), math.floor(east) + 1):
            lon_wrapped = (lon + 180) % 360 - 180
            ns, ew = "N" if lat >= 0 else "S", "E" if lon_wrapped >= 0 else "W"
            names.append(f"Copernicus_DSM_COG_10_{ns}{abs(lat):02d}_00_{ew}{abs(lon_wrapped):03d}_00_DEM")
    return names


def polar_tiles(bounds) -> list[str]:
    """2 m tiles from ArcticDEM (north of 60 degrees) or REMA (Antarctica)."""
    south, north = bounds[1], bounds[3]
    if north >= 60:
        collection = "arcticdem-mosaics-v4.1-2m"
    elif south <= -60:
        collection = "rema-mosaics-v2.0-2m"
    else:
        return []
    query = {"collections": [collection], "bbox": list(bounds), "limit": 20}
    reply = cache.document("polar", query, lambda: request_json("POST", PGC_STAC, json=query))
    return [item["assets"]["dem"]["href"] for item in reply["features"] if "dem" in item["assets"]]


def _warp(urls: list[str], frame: LocalFrame, grid: Grid, missing_ok: bool) -> np.ndarray:
    result = np.full((grid.size, grid.size), np.nan, np.float32)
    for url in urls:
        try:
            source = rasterio.open(f"/vsicurl/{url}")
        except RasterioIOError as error:
            # Copernicus has no tile where there is only sea.
            if missing_ok and ("404" in str(error) or "does not exist" in str(error)):
                continue
            raise
        with source, WarpedVRT(
            source, crs=frame.crs, transform=grid.transform, width=grid.size, height=grid.size,
            resampling=Resampling.cubic if grid.spacing <= source.res[0] * 1.5 or source.crs.is_geographic else Resampling.bilinear,
            src_nodata=source.nodata, nodata=-32768.0, dtype="float32",
        ) as view:
            block = view.read(1)
        block[(block <= -1000) | (block > 9000)] = np.nan
        result = np.where(np.isnan(result), block, result)
    return result


def copernicus(frame: LocalFrame, grid: Grid) -> np.ndarray:
    names = copernicus_tiles(frame.bounds(grid.half + 100))
    key = [names, frame.lat, frame.lon, grid.size, grid.spacing, 2]
    data = cache.array("cop30", key, lambda: _warp([COPERNICUS.format(n) for n in names], frame, grid, True))
    return np.nan_to_num(data, nan=0.0)


def despike(height: np.ndarray, limit: float) -> np.ndarray:
    """Replace single-cell spikes, which stereo matching leaves on water and spray."""
    median = ndimage.median_filter(height, size=5)
    return np.where(np.abs(height - median) > limit, median, height)


def fetch(frame: LocalFrame) -> Elevation:
    near_grid, far_grid = Grid(NEAR_SIZE, NEAR_SPACING), Grid(FAR_SIZE, FAR_SPACING)
    credits = [{"source": "Copernicus DEM GLO-30", "license": "Copernicus DEM licence (free)",
                "credit": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA",
                "url": "https://registry.opendata.aws/copernicus-dem/"}]
    with rasterio.Env(**GDAL_ENV):
        far, base = copernicus(frame, far_grid), copernicus(frame, near_grid)
        fine_urls = polar_tiles(frame.bounds(near_grid.half + 10))
        if fine_urls:
            key = [fine_urls, frame.lat, frame.lon, NEAR_SIZE, NEAR_SPACING, 1]
            fine = cache.array("polar2m", key, lambda: _warp(fine_urls, frame, near_grid, False))
    if fine_urls:
        valid = np.isfinite(fine)
        if valid.mean() > 0.6:
            shift = float(np.median((fine - base)[valid & (base != 0)]))
            fine = fine - shift
            # Fill gaps with Copernicus plus the local difference, so no step appears.
            gap = np.where(valid, fine - base, 0.0)
            weight = ndimage.gaussian_filter(valid.astype(np.float32), 24)
            local = ndimage.gaussian_filter(gap.astype(np.float32), 24) / np.maximum(weight, 1e-3)
            near = np.where(valid, fine, base + np.where(weight > 1e-3, local, 0)).astype(np.float32)
            name = "ArcticDEM" if frame.lat > 0 else "REMA"
            credits.append({"source": f"{name} 2 m mosaic", "license": "CC BY 4.0",
                            "credit": f"{name}, Polar Geospatial Center, University of Minnesota", "url": "https://www.pgc.umn.edu/data/"})
            return Elevation(despike(near, 12.0), far, f"{name} 2 m", 2.0, shift, float(1 - valid.mean()), credits)
    return Elevation(base, far, "Copernicus GLO-30", 30.0, 0.0, 0.0, credits)
