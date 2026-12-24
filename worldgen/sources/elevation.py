"""Elevation from the finest free source that covers a place.

ArcticDEM and REMA hold 2 m heights above the ellipsoid. Copernicus holds 30 m
heights above sea level and covers all land, so it is the reference for both.
"""

from __future__ import annotations

import importlib
import math
import pkgutil
from dataclasses import dataclass

import numpy as np
from rasterio.enums import Resampling
from scipy import ndimage

from .. import cache
from ..config import FAR_SIZE, FAR_SPACING, NEAR_SIZE, NEAR_SPACING
from ..geo import Grid, LocalFrame
from . import raster
from .http import request_json

PGC_STAC = "https://stac.pgc.umn.edu/api/v1/search"
COPERNICUS = "https://copernicus-dem-30m.s3.amazonaws.com/{0}/{0}.tif"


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
    # Copernicus has no tile where there is only sea.
    return raster.read(urls, frame, grid, resampling=Resampling.cubic, missing_ok=missing_ok,
                       valid=lambda block: (block > -1000) & (block <= 9000))[0]


def copernicus(frame: LocalFrame, grid: Grid) -> np.ndarray:
    names = copernicus_tiles(frame.bounds(grid.half + 100))
    key = [names, frame.lat, frame.lon, grid.size, grid.spacing, 2]
    data = cache.array("cop30", key, lambda: _warp([COPERNICUS.format(n) for n in names], frame, grid, True))
    return np.nan_to_num(data, nan=0.0)


def despike(height: np.ndarray, limit: float) -> np.ndarray:
    """Replace single-cell spikes, which stereo matching leaves on water and spray."""
    median = ndimage.median_filter(height, size=5)
    return np.where(np.abs(height - median) > limit, median, height)


def polar(frame: LocalFrame, grid: Grid):
    urls = polar_tiles(frame.bounds(grid.half + 10))
    if not urls:
        return None
    key = [urls, frame.lat, frame.lon, grid.size, grid.spacing, 1]
    name = "ArcticDEM" if frame.lat > 0 else "REMA"
    return cache.array("polar2m", key, lambda: _warp(urls, frame, grid, False)), 2.0, f"{name} 2 m", {
        "source": f"{name} 2 m mosaic", "license": "CC BY 4.0",
        "credit": f"{name}, Polar Geospatial Center, University of Minnesota", "url": "https://www.pgc.umn.edu/data/"}


def national(frame: LocalFrame, grid: Grid):
    """Finer national data. Every module named elevation_<country> offers covers(lat, lon) and read(frame, grid)."""
    package = importlib.import_module(__package__)
    for found in pkgutil.iter_modules(package.__path__):
        if found.name.startswith("elevation_"):
            module = importlib.import_module(f"{__package__}.{found.name}")
            if module.covers(frame.lat, frame.lon):
                return module.read(frame, grid)
    return None


def merge(fine: np.ndarray, base: np.ndarray, above_sea: bool) -> tuple[np.ndarray, float]:
    """Fill the gaps of the fine heights, and move them to sea level when they are above the ellipsoid.

    National surveys are above sea level already. They must not be moved: they show
    the ground, Copernicus shows tree tops, and in a forest that looks like an offset.
    """
    valid = np.isfinite(fine)
    shift = 0.0 if above_sea else float(np.median((fine - base)[valid & (base != 0)]))
    fine = fine - shift
    # Fill gaps with Copernicus plus the local difference, so no step appears.
    gap = np.where(valid, fine - base, 0.0)
    weight = ndimage.gaussian_filter(valid.astype(np.float32), 24)
    local = ndimage.gaussian_filter(gap.astype(np.float32), 24) / np.maximum(weight, 1e-3)
    near = np.where(valid, fine, base + np.where(weight > 1e-3, local, 0)).astype(np.float32)
    return despike(near, 12.0), shift


def fetch(frame: LocalFrame, log=print) -> Elevation:
    near_grid, far_grid = Grid(NEAR_SIZE, NEAR_SPACING), Grid(FAR_SIZE, FAR_SPACING)
    credits = [{"source": "Copernicus DEM GLO-30", "license": "Copernicus DEM licence (free)",
                "credit": "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA",
                "url": "https://registry.opendata.aws/copernicus-dem/"}]
    far, base = copernicus(frame, far_grid), copernicus(frame, near_grid)
    for finer in (polar, national):
        try:
            answer = finer(frame, near_grid)
        except Exception as error:  # a national server may be down; the scene still works at 30 m
            log(f"      finer elevation not available: {error}")
            continue
        if answer is None:
            continue
        fine, resolution, name, credit = answer
        covered = float(np.isfinite(fine).mean())
        if covered > 0.6:
            near, shift = merge(fine, base, above_sea=finer is national)
            return Elevation(near, far, name, resolution, shift, 1 - covered, credits + [credit])
    return Elevation(base, far, "Copernicus GLO-30", 30.0, 0.0, 0.0, credits)
