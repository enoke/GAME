"""What covers the ground, and its colour from space."""

from __future__ import annotations

import math

import numpy as np
from rasterio.enums import Resampling

from .. import cache
from ..geo import Grid, LocalFrame
from . import raster

WORLDCOVER = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_{}_Map.tif"
SENTINEL = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/{}/ESA_WorldCover_10m_2021_v200_{}_S2RGBNIR.tif"

TREE, SHRUB, GRASS, CROP, BUILT, BARE, SNOW, WATER, WETLAND, MANGROVE, MOSS = 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100
NAMES = {TREE: "樹林", SHRUB: "灌木", GRASS: "草地", CROP: "農地", BUILT: "建成區", BARE: "裸地", SNOW: "雪與冰",
         WATER: "水", WETLAND: "濕地", MANGROVE: "紅樹林", MOSS: "苔蘚與地衣"}

CREDITS = [
    {"source": "ESA WorldCover 2021 v200", "license": "CC BY 4.0", "url": "https://esa-worldcover.org/",
     "credit": "© ESA WorldCover project / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium"},
    {"source": "ESA WorldCover Sentinel-2 composite 2021", "license": "CC BY 4.0", "url": "https://registry.opendata.aws/esa-worldcover-vito-composites/",
     "credit": "Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium"},
]


def tile_names(bounds, step: int) -> list[str]:
    west, south, east, north = bounds
    names = []
    for lat in range(math.floor(south / step) * step, math.floor(north) + 1, step):
        for lon in range(math.floor(west / step) * step, math.floor(east) + 1, step):
            lon = (lon + 180) % 360 - 180
            names.append(f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}{'E' if lon >= 0 else 'W'}{abs(lon):03d}")
    return names


def classes(frame: LocalFrame, grid: Grid) -> np.ndarray:
    """WorldCover class per vertex. Open sea has no tile and counts as water."""
    urls = [WORLDCOVER.format(n) for n in tile_names(frame.bounds(grid.half + 50), 3)]
    how = Resampling.nearest if grid.spacing < 10 else Resampling.mode
    data = cache.array("cover", [urls, frame.lat, frame.lon, grid.size, grid.spacing, 1],
                       lambda: raster.read(urls, frame, grid, resampling=how, valid=lambda b: b > 0)[0])
    return np.nan_to_num(data, nan=WATER).astype(np.uint8)


def reflectance(frame: LocalFrame, grid: Grid) -> np.ndarray:
    """Red, green, blue and near infrared as reflectance 0-1, shape (size, size, 4), NaN where unknown."""
    names = tile_names(frame.bounds(grid.half + 50), 1)
    urls = [SENTINEL.format(n[:3], n) for n in names]
    how = Resampling.cubic if grid.spacing < 10 else Resampling.average
    data = cache.array("sentinel", [urls, frame.lat, frame.lon, grid.size, grid.spacing, 1],
                       lambda: raster.read(urls, frame, grid, bands=(1, 2, 3, 4), resampling=how, valid=lambda b: b > 0).astype(np.float16))
    return np.clip(np.moveaxis(data.astype(np.float32), 0, 2) / 10000.0, 0, 1)
