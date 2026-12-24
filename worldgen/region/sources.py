"""Copies of the source data of a whole region, so that its squares are built without asking a server again."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .. import cache
from ..geo import Grid
from ..sources import canopy, elevation, elevation_taiwan, houses_taiwan, landcover, raster
from . import SIDE, WIDE_HALF, WIDE_SIZE, WIDE_SPACING, Region


def _files(region: Region) -> dict[str, object]:
    bounds = region.frame.bounds(WIDE_HALF + 1000)
    urls = [elevation.COPERNICUS.format(n) for n in elevation.copernicus_tiles(bounds)]
    urls += [landcover.WORLDCOVER.format(n) for n in landcover.tile_names(bounds, 3)]
    urls += [landcover.SENTINEL.format(n[:3], n) for n in landcover.tile_names(bounds, 1)]
    return {url: region.work / "sources" / url.rsplit("/", 1)[-1] for url in urls}


def download(region: Region, log=print) -> None:
    bounds = region.frame.bounds(WIDE_HALF + 1000)
    jobs = {f"{path.name[:44]}": lambda u=url, p=path: raster.copy(u, bounds, p) for url, path in _files(region).items()}
    jobs |= {f"canopy_{name}.tif": lambda n=name: canopy.copy(n, bounds, region.work / "sources" / f"canopy_{n}.tif") for name in canopy.squares(bounds)}
    if elevation_taiwan.covers(region.lat, region.lon):
        jobs["內政部 DTM 20 m"] = lambda: elevation_taiwan.keep(bounds, region.work / "sources" / "dtm.npz")
    with ThreadPoolExecutor(4) as pool:
        for name, job in {name: pool.submit(job) for name, job in jobs.items()}.items():
            log(f"      {name}: {'ready' if job.result() is not False else 'only sea'}")


def houses(region: Region, squares: list[tuple[int, int]], log=print) -> None:
    """Outlines of all buildings in and around the squares."""
    if not houses_taiwan.covers(region.lat, region.lon):
        return
    cells = set()
    for column, row in squares:
        cells.update(houses_taiwan._cells(region.square(column, row)[0].bounds(SIDE / 2 + 400)))
    for number, (south, west) in enumerate(sorted(cells)):
        step = houses_taiwan.CELL
        if not houses_taiwan._path((south, west)).exists():
            log(f"      buildings, part {number + 1} of {len(cells)}")
            houses_taiwan.download(((west + 0.01) * step, (south + 0.01) * step, (west + 0.99) * step, (south + 0.99) * step), log)


def use(region: Region) -> None:
    """Read from the copies from now on. Every process that builds squares calls this once."""
    cache.keep_arrays = False
    raster.local.update({url: str(path) for url, path in _files(region).items() if path.exists()})
    path = region.work / "sources" / "dtm.npz"
    if path.exists():
        elevation_taiwan.keep(None, path)


def wide_grid() -> Grid:
    return Grid(WIDE_SIZE, WIDE_SPACING)


def heights(frame, grid) -> tuple[np.ndarray, np.ndarray]:
    """The ground as surveyed, and where the open sea is."""
    base = elevation.copernicus(frame, grid)
    answer = None
    for finer in (elevation.polar, elevation.national):
        answer = answer or finer(frame, grid)
    if answer is None:
        return base, base == 0
    fine = answer[0]
    if not np.isfinite(fine).any():
        return base, base == 0
    sea = (base < 0.4) & ~np.isfinite(fine)
    near = elevation.merge(fine, base, above_sea=answer[2].startswith(("內政部", "國土")) or answer[1] > 2)[0]
    return near, sea
