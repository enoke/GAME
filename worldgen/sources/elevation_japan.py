"""Bare-ground heights for Japan from the elevation tiles of the Geospatial
Information Authority (GSI). Aerial laser scans give 1 m in many places.

Heights are above mean sea level in Tokyo Bay, so they need no datum shift. Water
has no laser heights; the 10 m model fills it with the level of the lake. The sea
stays empty.

Tiles: https://maps.gsi.go.jp/development/ichiran.html
Encoding: https://maps.gsi.go.jp/development/demtile.html
Terms: https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html
"""

from __future__ import annotations

import io
import math
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from scipy import ndimage

from .. import cache
from ..geo import Grid, LocalFrame
from .http import _session

TILE = "https://cyberjapandata.gsi.go.jp/xyz/{}/{}/{}/{}.png"
# Best first: layer, deepest zoom level, short name, metres between measured points.
LAYERS = [("dem1a_png", 17, "DEM1A", 1.0), ("dem5a_png", 15, "DEM5A", 5.0), ("dem5b_png", 15, "DEM5B", 5.0),
          ("dem5c_png", 15, "DEM5C", 5.0), ("dem_png", 14, "DEM10B", 10.0)]
CREDIT = {"source": "GSI Japan elevation tiles (Fundamental Geospatial Data DEM)",
          "license": "Public Data License 1.0 (compatible with CC BY 4.0)",
          "credit": "地理院タイル（標高タイル（基盤地図情報数値標高モデル））を加工して作成 / made by processing GSI elevation tiles",
          "url": "https://maps.gsi.go.jp/development/ichiran.html"}
# South, west, north, east. Drawn so that no other country falls inside.
AREAS = [(41.3, 139.2, 45.6, 149.0), (33.4, 135.0, 41.6, 142.2), (32.6, 130.7, 36.4, 135.0), (30.0, 128.3, 34.0, 132.2),
         (34.0, 129.1, 34.8, 129.6), (24.0, 138.9, 35.0, 142.4), (24.0, 122.9, 30.1, 131.4), (24.2, 153.9, 24.4, 154.1)]
JOIN = 30.0  # metres over which a gap filled from a coarser layer adapts to its edge


def covers(lat: float, lon: float) -> bool:
    return any(s <= lat <= n and w <= lon <= e for s, w, n, e in AREAS)


def decode(png: bytes) -> np.ndarray:
    red, green, blue = np.moveaxis(np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(np.int32), 2, 0)
    value = red * 65536 + green * 256 + blue
    height = np.where(value < 2**23, value, value - 2**24) * 0.01
    return np.where(value == 2**23, np.nan, height).astype(np.float32)


def _tile(layer: str, zoom: int, x: int, y: int) -> np.ndarray | None:
    path = cache.path_for("gsi", [layer, zoom, x, y], ".png")
    if path.exists():
        path.touch()
        data = path.read_bytes()
    else:
        reply = _session.get(TILE.format(layer, zoom, x, y), timeout=30)
        if reply.status_code != 404:
            reply.raise_for_status()
        data = reply.content if reply.ok else b""  # an empty file remembers that there is no tile
        partial = path.with_name(path.name + ".partial")
        partial.write_bytes(data)
        partial.replace(path)
    return decode(data) if data else None


def _pixels(lat, lon, zoom: int):
    """Web Mercator pixel position of every point; whole numbers are pixel centres."""
    side = 256 * 2**zoom
    x = (np.asarray(lon) + 180) / 360 * side - 0.5
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * side - 0.5
    return x, y


def _layer(layer: str, zoom: int, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Bilinear heights at the points, NaN where one of the four neighbours is missing."""
    x, y = _pixels(lat, lon, zoom)
    left, top = int(x.min()) // 256, int(y.min()) // 256
    columns, rows = int(x.max() + 1) // 256 - left + 1, int(y.max() + 1) // 256 - top + 1
    wanted = np.zeros((rows, columns), bool)
    for dx in (0, 1):
        for dy in (0, 1):
            wanted[(y.astype(int) + dy) // 256 - top, (x.astype(int) + dx) // 256 - left] = True
    places = np.argwhere(wanted)
    sheet = np.full((rows * 256, columns * 256), np.nan, np.float32)
    with ThreadPoolExecutor(4) as pool:
        for (row, column), tile in zip(places, pool.map(lambda p: _tile(layer, zoom, left + int(p[1]), top + int(p[0])), places)):
            if tile is not None:
                sheet[row * 256:row * 256 + 256, column * 256:column * 256 + 256] = tile
    return ndimage.map_coordinates(sheet, [y - top * 256, x - left * 256], order=1, output=np.float32, mode="nearest")


def fill(fine: np.ndarray, coarse: np.ndarray, spacing: float) -> np.ndarray:
    """Close the gaps of the fine heights without a step at their edge. Water stays level."""
    known = np.isfinite(fine)
    gap = ~known & np.isfinite(coarse)
    if not known.any() or not gap.any():
        return np.where(known, fine, coarse)
    both = known & np.isfinite(coarse)
    reach = JOIN / spacing
    difference = ndimage.gaussian_filter(np.where(both, fine - coarse, 0).astype(np.float32), reach / 3)
    weight = ndimage.gaussian_filter(both.astype(np.float32), reach / 3)
    fade = np.clip(1 - ndimage.distance_transform_edt(~known) / reach, 0, 1)
    solid = np.nan_to_num(coarse, nan=-9999.0)
    level = ndimage.maximum_filter(solid, 5) - ndimage.minimum_filter(solid, 5) < 0.02
    correction = np.where(level, 0, difference / np.maximum(weight, 1e-3) * fade)
    return np.where(gap, coarse + correction, fine).astype(np.float32)


def read(frame: LocalFrame, grid: Grid) -> tuple[np.ndarray, float, str, dict]:
    """Heights, metres between measured points of the main layer, source name and credit."""
    gx, gy = np.meshgrid(grid.x(), grid.y())
    lat, lon = frame.to_latlon(gx, gy)
    result = np.full(gx.shape, np.nan, np.float32)
    ground = 40075016.686 * math.cos(math.radians(frame.lat)) / 256  # metres per pixel at zoom 0
    needed = max(0, math.ceil(math.log2(ground / (grid.spacing * 1.01))))
    shares = []
    for layer, deepest, name, metres in LAYERS:
        gap = np.isnan(result)
        if not gap.any():
            break
        # A margin of known ground around each gap lets the two layers be compared there.
        near_gap = ndimage.binary_dilation(gap, iterations=max(1, int(JOIN / grid.spacing))) if not gap.all() else gap
        coarse = np.full(gx.shape, np.nan, np.float32)
        coarse[near_gap] = _layer(layer, min(deepest, needed), lat[near_gap], lon[near_gap])
        result = fill(result, coarse, grid.spacing)
        shares.append((float((gap & np.isfinite(result)).mean()), name, metres))
    shares = [s for s in shares if s[0] >= 0.0005]
    if not shares:
        return result, float("nan"), "GSI Japan (no data)", CREDIT
    text = ", ".join(f"{name} {metres:g} m {share:.1%}" for share, name, metres in shares)
    return result, max(shares)[2], f"GSI Japan {text}", CREDIT
