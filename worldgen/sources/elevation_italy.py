"""Bare-ground heights of Italy on a 10 m grid: TINITALY 1.1 by INGV.

The institute offers a web coverage service, so only the window around a place is
downloaded (about 1 MB). Heights are metres above mean sea level. The model comes
from contour lines and spot heights of the regional maps, so buildings are not in it.

In towns the maps have few heights, and the model bridges the gaps with large flat
triangles that can float several metres above a valley. The ground cannot lie above
the surface that a satellite sees, so Copernicus pulls such places down.
"""

from __future__ import annotations

import time

import numpy as np
import requests
from pyproj import Transformer
from rasterio.enums import Resampling
from rasterio.io import MemoryFile
from rasterio.warp import reproject
from scipy import ndimage

from .. import cache
from ..config import USER_AGENT
from ..geo import Grid, LocalFrame

SERVICE = "https://tinitaly.pi.ingv.it/TINItaly_1_1/wcs"
COVERAGE = "TINItaly_1_1__tinitaly_dem"
CRS = "EPSG:32632"  # the whole country is stored in zone 32
STEP = 10
CREDIT = {"source": "TINITALY 1.1, digital elevation model of Italy, 10 m", "license": "CC BY 4.0",
          "credit": "Tarquini S., Isola I., Favalli M., Battistini A., Dotta G. (2023), INGV, doi:10.13127/tinitaly/1.1",
          "url": "https://tinitaly.pi.ingv.it/"}


def covers(lat: float, lon: float) -> bool:
    """A box around Italy. Neighbouring countries inside it come back empty and fall back to Copernicus."""
    return 35.4 < lat < 47.2 and 6.5 < lon < 18.7


def window(frame: LocalFrame, half: float) -> tuple[int, int, int, int]:
    """West, south, east, north in zone 32, widened to whole cells."""
    to_zone = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
    edge = np.linspace(-half, half, 9)
    x, y = np.meshgrid(edge, edge)
    lat, lon = frame.to_latlon(x.ravel(), y.ravel())
    east, north = to_zone.transform(lon, lat)
    down, up = lambda v: int(np.floor(v / STEP)) * STEP, lambda v: int(np.ceil(v / STEP)) * STEP
    return down(min(east)), down(min(north)), up(max(east)), up(max(north))


def _download(box: tuple[int, int, int, int]) -> bytes:
    west, south, east, north = box
    query = [("service", "WCS"), ("version", "2.0.1"), ("request", "GetCoverage"), ("coverageId", COVERAGE), ("format", "image/tiff"),
             ("subset", f"E({west},{east})"), ("subset", f"N({south},{north})")]
    for attempt in range(3):
        try:
            reply = requests.get(SERVICE, params=query, headers={"User-Agent": USER_AGENT}, timeout=60)
            reply.raise_for_status()
            if reply.content[:4] not in (b"II*\0", b"MM\0*", b"II+\0"):
                raise OSError(f"TINITALY sent no picture: {reply.text[:200]}")
            return reply.content
        except OSError:  # includes every requests exception
            if attempt == 2:
                raise
            time.sleep(3 * (attempt + 1))
    raise AssertionError


def settle(height: np.ndarray, surface: np.ndarray, spacing: float) -> np.ndarray:
    """Lower gentle ground that floats above the surface model.

    Streets and squares are where the two come closest, so the upper quarter of the
    difference within about 60 m tells how far the ground floats. Steep land is left
    alone: there a small sideways offset looks like a height difference.
    """
    step = max(1, round(10 / spacing))
    known = np.where(np.isfinite(height), height, surface)
    excess = (known - surface)[::step, ::step]
    excess = ndimage.percentile_filter(excess, 75, size=13)
    broad = ndimage.gaussian_filter(surface[::step, ::step], 5)
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(broad, spacing * step))))
    gentle = np.clip((16 - slope) / 6, 0, 1)
    lower = ndimage.gaussian_filter(np.maximum(excess - 1.5, 0) * gentle, 3)
    row, col = np.meshgrid(np.arange(height.shape[0]) / step, np.arange(height.shape[1]) / step, indexing="ij")
    return (height - ndimage.map_coordinates(lower, [row, col], order=1, mode="nearest")).astype(np.float32)


def read(frame: LocalFrame, grid: Grid) -> tuple[np.ndarray, float, str, dict]:
    """Heights on the local grid with NaN gaps, the resolution, the source name and its credit."""
    from .elevation import copernicus  # that module looks for this one

    box = window(frame, grid.half + 60)

    def build() -> np.ndarray:
        with MemoryFile(_download(box)) as memory, memory.open() as source:
            height = source.read(1).astype(np.float32)
            height[~((height > -100) & (height < 4900))] = np.nan  # the sea and other countries are empty
            result = np.full((grid.size, grid.size), np.nan, np.float32)
            reproject(height, result, src_transform=source.transform, src_crs=source.crs, src_nodata=np.nan,
                      dst_transform=grid.transform, dst_crs=frame.crs, dst_nodata=np.nan, resampling=Resampling.cubic)
        return settle(result, copernicus(frame, grid), grid.spacing)

    data = cache.array("tinitaly", [box, frame.lat, frame.lon, grid.size, grid.spacing, 2], build)
    return data, float(STEP), "TINITALY 10 m", CREDIT
