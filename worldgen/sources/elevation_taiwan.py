"""Bare-ground heights of Taiwan on a 20 m grid, from the Ministry of the Interior.

The survey is published as one zip per county. The server answers range requests,
so only the zip directories and the few map sheets around a place are downloaded.
Heights are metres above mean sea level (TWVD2001), positions TWD97 / TM2 zone 121.
"""

from __future__ import annotations

import csv
import io
import math
import re
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from rasterio.enums import Resampling
from rasterio.transform import Affine
from rasterio.warp import reproject

from .. import cache
from ..config import USER_AGENT
from ..geo import Grid, LocalFrame

LISTING = ("https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/B6219841-E247-4743-958D-77FB61067092"
           "/resource/D788C60B-33CB-4A84-A438-EC6E8B7060F1/download")
CRS = "EPSG:3826"
STEP = 20
SHEET = 0.025  # degrees covered by one map sheet
CREDIT = {"source": "2026年版全臺灣20公尺網格數值地形模型DTM", "license": "政府資料開放授權條款-第1版 (compatible with CC BY 4.0)",
          "credit": "內政部地政司", "url": "https://data.gov.tw/dataset/178729"}


def _get(url: str, first: int | None = None, last: int | None = None, attempts: int = 3) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if first is not None:
        headers["Range"] = f"bytes={first}-{last}"
    for attempt in range(attempts):
        try:
            reply = requests.get(url, headers=headers, timeout=40)
            reply.raise_for_status()
            if first is not None and reply.status_code != 206:
                raise OSError(f"server ignored the range request: {url}")
            return reply.content
        except OSError:  # includes every requests exception
            if attempt == attempts - 1:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise AssertionError


class _Remote(io.RawIOBase):
    """Just enough of a file for zipfile to read the directory at the end of a remote zip."""

    def __init__(self, url: str):
        self.url, self.position = url, 0
        with requests.get(url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"}, timeout=40) as reply:
            reply.raise_for_status()
            self.size = int(reply.headers["Content-Range"].split("/")[1])

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = 0) -> int:
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer) -> int:
        if self.position >= self.size:
            return 0
        data = _get(self.url, self.position, min(self.size, self.position + len(buffer)) - 1)
        buffer[:len(data)] = data
        self.position += len(data)
        return len(data)


def _directory(url: str) -> dict[str, list]:
    with zipfile.ZipFile(io.BufferedReader(_Remote(url), 1 << 18)) as archive:
        return {entry.filename[:8]: [url, entry.header_offset, entry.compress_size, entry.CRC]
                for entry in archive.infolist() if re.fullmatch(r"\d{8}dem\.grd", entry.filename)}


def _index() -> dict[str, list]:
    """Where each map sheet is stored: [zip, offset, length, checksum]."""
    def build():
        rows = csv.DictReader(io.StringIO(_get(LISTING).decode("utf-8-sig")))
        urls = [row["連結網址"].strip() for row in rows if row["圖資名稱"].startswith("分幅_") and "20MDEM" in row["圖資名稱"]]
        with ThreadPoolExecutor(4) as pool:
            found = list(pool.map(_directory, urls))
        return {sheet: place for part in found for sheet, place in part.items()}

    return cache.document("twdtm_index", [LISTING, 1], build)


def sheet_name(lat: float, lon: float) -> str:
    """1:5,000 sheet. Half-degree block, quadrant (1 NE, 2 SE, 3 SW, 4 NW), then 10 x 10 cells from the north-west."""
    column, row = math.floor(lon / SHEET + 1e-9), math.floor(lat / SHEET + 1e-9)
    block_x, block_y = column // 20, row // 20
    east, north = column % 20 >= 10, row % 20 >= 10
    quadrant = {(True, True): 1, (True, False): 2, (False, False): 3, (False, True): 4}[east, north]
    return f"{block_x - 146:02d}{block_y - 27:02d}{quadrant}{(9 - row % 10) * 10 + column % 10 + 1:03d}"


def sheets(bounds) -> list[str]:
    west, south, east, north = bounds
    columns = range(math.floor(west / SHEET), math.floor(east / SHEET) + 1)
    rows = range(math.floor(south / SHEET), math.floor(north / SHEET) + 1)
    return [sheet_name((r + 0.5) * SHEET, (c + 0.5) * SHEET) for r in rows for c in columns]


def covers(lat: float, lon: float) -> bool:
    """True on the main island and the islands east of 120 E, which share one map projection."""
    return 21.8 < lat < 25.4 and 120.0 <= lon < 122.1 and sheet_name(lat, lon) in _index()


def _sheet(place: list) -> np.ndarray:
    """Rows of easting, northing, height."""
    url, offset, length, checksum = place
    # The local header repeats the name and may add extra fields, so read a little more.
    data = _get(url, offset, offset + 30 + 512 + length)
    start = 30 + int.from_bytes(data[26:28], "little") + int.from_bytes(data[28:30], "little")
    method = int.from_bytes(data[8:10], "little")
    body = data[start:start + length]
    text = zlib.decompress(body, -15) if method == 8 else body
    if zlib.crc32(text) != checksum:
        raise OSError(f"map sheet damaged: {url}")
    return np.array(text.split(), np.float64).reshape(-1, 3)


def _mosaic(names: list[str]) -> tuple[np.ndarray, Affine]:
    index = _index()
    with ThreadPoolExecutor(4) as pool:
        points = np.concatenate(list(pool.map(_sheet, [index[n] for n in names if n in index])))
    points = points[(points[:, 2] > -100) & (points[:, 2] < 4000)]
    west, north = points[:, 0].min(), points[:, 1].max()
    column, row = np.rint((points[:, 0] - west) / STEP).astype(int), np.rint((north - points[:, 1]) / STEP).astype(int)
    height = np.full((row.max() + 1, column.max() + 1), np.nan, np.float32)
    height[row, column] = points[:, 2]
    return height, Affine(STEP, 0, west - STEP / 2, 0, -STEP, north + STEP / 2)


whole: tuple[np.ndarray, Affine] | None = None  # the heights of a larger area, while a region is built


def keep(bounds, path) -> None:
    """Load the heights of a whole region once, and keep them in a file for the next time."""
    global whole
    if not path.exists():
        height, transform = _mosaic(sheets(bounds))
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, height=height, transform=np.array(transform)[:6])
    with np.load(path) as data:
        whole = data["height"], Affine(*data["transform"])


def read(frame: LocalFrame, grid: Grid) -> tuple[np.ndarray, float, str, dict]:
    """Heights on the local grid with NaN gaps, the resolution, the source name and its credit."""
    names = sheets(frame.bounds(grid.half + 100))

    def build() -> np.ndarray:
        height, transform = whole or _mosaic(names)
        result = np.full((grid.size, grid.size), np.nan, np.float32)
        reproject(height, result, src_transform=transform, src_crs=CRS, src_nodata=np.nan,
                  dst_transform=grid.transform, dst_crs=frame.crs, dst_nodata=np.nan, resampling=Resampling.cubic)
        return result

    data = cache.array("twdtm", [names, frame.lat, frame.lon, grid.size, grid.spacing, 1], build)
    return data, float(STEP), "內政部 DTM 20 m", CREDIT
