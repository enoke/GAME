"""A local copy of the map for a whole region, cut from a country file of Geofabrik.

The public query servers are often busy and are not meant for areas as large as a
county. The cells written here answer the same questions without asking them.
Elements look like the answers of Overpass, so osm.py treats both alike.
"""

from __future__ import annotations

import gzip
import json
import math
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..config import MAPS_DIR

CELL = 0.05  # degrees
KEYS = ("waterway", "natural", "highway", "building", "landuse", "leisure", "amenity", "building:part", "man_made", "historic", "tourism", "barrier", "railway", "aeroway", "power")
AREA_KEYS = ("building", "building:part", "natural", "landuse", "leisure", "amenity", "waterway", "tourism", "highway")


def _cell(lat: float, lon: float) -> tuple[int, int]:
    return math.floor(lat / CELL + 1e-9), math.floor(lon / CELL + 1e-9)


def _path(cell: tuple[int, int]) -> Path:
    return MAPS_DIR / "cells" / f"{cell[0]}_{cell[1]}.json.gz"


def covers(bounds) -> bool:
    west, south, east, north = bounds
    low, high = _cell(south, west), _cell(north, east)
    return all(_path((r, c)).exists() for r in range(low[0], high[0] + 1) for c in range(low[1], high[1] + 1))


def _load(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def elements(bounds) -> list[dict]:
    """Everything that touches the box: west, south, east, north."""
    west, south, east, north = bounds
    low, high = _cell(south, west), _cell(north, east)
    cells = [_path((r, c)) for r in range(low[0], high[0] + 1) for c in range(low[1], high[1] + 1)]
    with ThreadPoolExecutor(4) as pool:
        parts = list(pool.map(_load, cells))
    found = {(e["type"], e["id"]): e for part in parts for e in part}
    return [e for e in found.values() if e["box"][0] <= east and e["box"][2] >= west and e["box"][1] <= north and e["box"][3] >= south]


def _finish(element: dict, nodes: list[dict]) -> dict:
    lats, lons = [n["lat"] for n in nodes], [n["lon"] for n in nodes]
    return element | {"box": [min(lons), min(lats), max(lons), max(lats)]}


def cut(source: Path, bounds, log=print) -> int:
    """Write the cells inside bounds from a country file. Returns the number of elements."""
    import osmium

    west, south, east, north = bounds
    inside = lambda box: box[0] <= east and box[2] >= west and box[1] <= north and box[3] >= south
    relations, wanted = [], set()
    for item in osmium.FileProcessor(str(source), osmium.osm.RELATION).with_filter(osmium.filter.KeyFilter(*AREA_KEYS)):
        tags = dict(item.tags)
        members = [(m.ref, m.role) for m in item.members if m.type == "w"]
        if tags.get("type") in ("multipolygon", "waterway") and members:
            relations.append((item.id, tags, members))
            wanted.update(ref for ref, _ in members)
    log(f"      {len(relations):,} areas made of several lines")
    outlines, found = {}, []
    points = lambda way: [{"lat": round(n.location.lat, 7), "lon": round(n.location.lon, 7)} for n in way.nodes if n.location.valid()]

    def tagged() -> None:
        # The filter runs in the library. A loop over every node of a country would take many minutes here.
        for item in osmium.FileProcessor(str(source), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.KeyFilter(*KEYS)):
            if item.is_node():
                if south <= item.location.lat <= north and west <= item.location.lon <= east:
                    place = {"lat": round(item.location.lat, 7), "lon": round(item.location.lon, 7)}
                    found.append(_finish({"type": "node", "id": item.id, "tags": dict(item.tags), **place}, [place]))
                continue
            first = item.nodes[0].location if len(item.nodes) else None
            if first is None or not first.valid() or not (west - 0.3 < first.lon < east + 0.3 and south - 0.3 < first.lat < north + 0.3):
                continue
            nodes = points(item)
            if len(nodes) > 1:
                way = _finish({"type": "way", "id": item.id, "tags": dict(item.tags), "geometry": nodes}, nodes)
                if inside(way["box"]):
                    found.append(way)

    def members_only() -> None:
        for item in osmium.FileProcessor(str(source), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.IdFilter(wanted)):
            outlines[item.id] = points(item)

    tagged()
    members_only()
    for number, tags, members in relations:
        parts = [{"type": "way", "role": role, "geometry": outlines[ref]} for ref, role in members if len(outlines.get(ref, ())) > 1]
        if parts:
            whole = _finish({"type": "relation", "id": number, "tags": tags, "members": parts}, [n for p in parts for n in p["geometry"]])
            if inside(whole["box"]):
                found.append(whole)
    cells = defaultdict(list)
    low, high = _cell(south, west), _cell(north, east)
    for row in range(low[0], high[0] + 1):
        for column in range(low[1], high[1] + 1):
            cells[row, column] = []
    for element in found:
        box = element["box"]
        first, last = _cell(box[1], box[0]), _cell(box[3], box[2])
        for row in range(max(first[0], low[0]), min(last[0], high[0]) + 1):
            for column in range(max(first[1], low[1]), min(last[1], high[1]) + 1):
                cells[row, column].append(element)
    (MAPS_DIR / "cells").mkdir(parents=True, exist_ok=True)

    def write(entry) -> None:
        cell, content = entry
        with gzip.open(_path(cell), "wt", encoding="utf-8", compresslevel=6) as handle:
            json.dump(content, handle, ensure_ascii=False, separators=(",", ":"))

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(write, cells.items()))
    log(f"      {len(found):,} map elements in {len(cells)} cells")
    return len(found)
