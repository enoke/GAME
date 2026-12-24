"""What has to be decided once for a whole region, so that its squares agree: water, bridges, colours."""

from __future__ import annotations

import pickle
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import ndimage

from .. import landmarks
from ..colour import luminance
from ..compose import bridges, ground, water
from ..compose.terrain import sample
from ..geo import Grid
from ..sources import landcover, osm, osm_extract
from . import FAR_SIZE, FAR_SPACING, WIDE_HALF, Region
from .sources import heights, use, wide_grid


def _wanted(tags: dict) -> bool:
    return ("waterway" in tags or tags.get("natural") == "water" or tags.get("landuse") in ("reservoir", "basin", "salt_pond")
            or "highway" in tags or tags.get("railway") in bridges.RAILS)


def _cell(job: tuple) -> list[dict]:
    path, frame = job
    found = [e for e in osm_extract._load(path) if _wanted(e.get("tags", {})) and (e["type"] != "node" or e["tags"].get("waterway") == "waterfall")]
    return [(e["type"], e["id"], osm.read(frame, [e])) for e in found]


def lines(region: Region) -> list[dict]:
    """Waters, roads and railways of the whole region."""
    west, south, east, north = region.frame.bounds(WIDE_HALF - 100)
    low, high = osm_extract._cell(south, west), osm_extract._cell(north, east)
    paths = [osm_extract._path((r, c)) for r in range(low[0], high[0] + 1) for c in range(low[1], high[1] + 1)]
    seen = {}
    with ProcessPoolExecutor(4) as pool:
        for part in pool.map(_cell, [(p, region.frame) for p in paths if p.exists()], chunksize=4):
            for kind, number, features in part:
                seen[kind, number] = features
    return [f for features in seen.values() for f in features]


def amend(region: Region, features: list[dict], log=print) -> list[dict]:
    """What landmarks know better than the map about water, roads and bridges."""
    boxes = np.array([[*np.min(p, 0), *np.max(p, 0)] for p in (np.reshape(f["points"], (-1, 2)) for f in features)])
    gone, fresh = set(), []
    for module in landmarks.everything():
        if not hasattr(module, "amend"):
            continue
        x, y = region.frame.to_local(*module.POSITION)
        reach = getattr(module, "REACH", 900.0) + 500
        near = [features[i] for i in np.nonzero((boxes[:, 0] < x + reach) & (boxes[:, 2] > x - reach) & (boxes[:, 1] < y + reach) & (boxes[:, 3] > y - reach))[0]]
        known = {id(f): f for f in near}
        try:
            module.amend(near)
        except Exception as error:
            log(f"      {module.NAME}: {type(error).__name__}: {error}")
            continue
        gone |= set(known) - {id(f) for f in near}
        fresh += [f for f in near if id(f) not in known and _wanted(f["tags"])]
    return [f for f in features if id(f) not in gone] + fresh


def make(region: Region, log=print) -> dict:
    use(region)
    frame, grid = region.frame, wide_grid()
    raw, sea = heights(frame, grid)
    log("      heights of the region ready")
    features = amend(region, lines(region), log)
    log(f"      {len(features):,} waters, roads and railways")
    height = lambda x, y: sample(raw, grid, x, y)
    waters = water.plan(features, height, fall=True)
    log(f"      {len(waters['courses']):,} courses of running water, {len(waters['still']):,} ponds and lakes, {len(waters['falls'])} waterfalls")
    decks = bridges.plan(features, height, WIDE_HALF)
    log(f"      {len(decks):,} bridges, {sum(w.length for w, _ in decks) / 1000:.0f} km")
    cover = landcover.classes(frame, grid)
    town = ground.ramp(ndimage.gaussian_filter((cover == landcover.BUILT).astype(np.float32), 450 / grid.spacing), 0.06, 0.2)
    plan = {"raw": raw.astype(np.float32), "sea": sea, "water": waters, "bridges": decks, "cover": cover, "town": town}
    store(region, plan)
    return plan


FIELDS = ("raw", "sea", "cover", "town")


def store(region: Region, plan: dict) -> None:
    region.work.mkdir(parents=True, exist_ok=True)
    for name in FIELDS:
        np.save(region.work / f"plan_{name}.npy", plan[name])
    with open(region.work / "plan.pkl", "wb") as handle:
        pickle.dump({k: v for k, v in plan.items() if k not in FIELDS}, handle, protocol=5)


def load(region: Region) -> dict:
    """The large fields stay on the disk and are shared by all processes that build squares."""
    with open(region.work / "plan.pkl", "rb") as handle:  # written by store()
        return pickle.load(handle) | {name: np.load(region.work / f"plan_{name}.npy", mmap_mode="r") for name in FIELDS}


def colours(region: Region, samples: list[tuple], photos: dict) -> dict:
    """One set of ground colours for the region, from samples of (share, reflectance, cover) of some of its squares."""
    share = np.concatenate([s[0] for s in samples], 1)[..., None]
    reflect = np.concatenate([s[1] for s in samples])[:, None]
    cover = np.concatenate([s[2] for s in samples])
    light = luminance(reflect[:, 0, :3])
    usual = {int(code): float(np.nanmedian(light[cover == code])) for code in np.unique(cover) if np.isfinite(light[cover == code]).sum() > 200}
    table = ground.palette(share, reflect, photos)
    return {"table": table, "usual": usual}


def far(region: Region, table: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    """Heights and colours of the land around the region, on a coarse grid."""
    from ..sources import elevation

    frame, grid = region.frame, Grid(FAR_SIZE, FAR_SPACING)
    height = elevation.copernicus(frame, grid)
    return height, ground.backdrop(height, grid, landcover.classes(frame, grid), landcover.reflectance(frame, grid), table)
