"""Whole cities and counties, built square by square and loaded around the player.

A region has one frame, so all of its squares fit together. Column and row count from the
centre of the region, column to the east and row to the south, 2048 m each.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import box, shape

from .. import cache
from ..config import ROOT, SCENES_DIR
from ..geo import Grid, LocalFrame
from ..sources.geocode import NOMINATIM
from ..sources.http import request_json

SIDE = 2048.0  # metres per square
SPACING = 2.0
CELLS = int(SIDE / SPACING)
MARGIN = 192  # cells around a square that are worked out as well, so that neighbours agree
WIDE_SPACING = 16.0  # the land beyond the loaded squares
WIDE_SIZE = 4096
WIDE_HALF = WIDE_SIZE * WIDE_SPACING / 2  # 32 squares from edge to edge, as many as the terrain plugin can hold
FAR_SIZE, FAR_SPACING = 2049, 60.0


def boundary(name: str):
    """The border of an administrative area in degrees."""
    params = {"q": name, "format": "jsonv2", "limit": 5, "polygon_geojson": 1, "polygon_threshold": 0.0002, "accept-language": "zh-TW"}
    hits = cache.document("boundary", params, lambda: request_json("GET", NOMINATIM, params=params))
    for hit in hits:
        if hit.get("category") == "boundary" and hit.get("geojson", {}).get("type") in ("Polygon", "MultiPolygon"):
            return shape(hit["geojson"]).buffer(0)
    raise LookupError(f"no area found for: {name}")


@dataclass
class Region:
    name: str
    lat: float
    lon: float
    areas: dict = field(default_factory=dict)  # name -> outline in degrees

    @property
    def folder(self) -> Path:
        return SCENES_DIR / self.name

    @property
    def work(self) -> Path:
        return ROOT / "data" / "regions" / self.name

    @property
    def frame(self) -> LocalFrame:
        return LocalFrame(self.lat, self.lon)

    @classmethod
    def create(cls, name: str, areas: list[str]) -> Region:
        found = {area: boundary(area) for area in areas}
        west, south, east, north = shapely.union_all(list(found.values())).bounds
        region = cls(name, round((south + north) / 2, 5), round((west + east) / 2, 5), found)
        region.work.mkdir(parents=True, exist_ok=True)
        (region.work / "region.json").write_text(json.dumps({"name": name, "lat": region.lat, "lon": region.lon, "areas": {k: shapely.to_wkt(v) for k, v in found.items()}}, ensure_ascii=False), "utf-8")
        return region

    @classmethod
    def load(cls, name: str) -> Region:
        data = json.loads((ROOT / "data" / "regions" / name / "region.json").read_text("utf-8"))
        return cls(data["name"], data["lat"], data["lon"], {k: shapely.from_wkt(v) for k, v in data["areas"].items()})

    def outline(self, area: str):
        """The border of an area in metres of the region."""
        frame = self.frame
        return shapely.transform(self.areas[area], lambda p: np.column_stack(frame.to_local(p[:, 1], p[:, 0]))).buffer(0)

    def squares(self, area: str) -> list[tuple[int, int]]:
        """Column and row of every square that the area touches, along a winding path, so that neighbours follow each other."""
        ground = self.outline(area).buffer(60)
        shapely.prepare(ground)
        limit = int(WIDE_HALF / SIDE)
        found = []
        for row in range(-limit, limit):
            line = [(column, row) for column in range(-limit, limit) if ground.intersects(box(column * SIDE, -(row + 1) * SIDE, (column + 1) * SIDE, -row * SIDE))]
            found += line if row % 2 else line[::-1]
        return found

    def square(self, column: int, row: int) -> tuple[LocalFrame, Grid]:
        """Frame and grid of a square with its margin. The frame has its centre in the middle of the square."""
        x, y = (column + 0.5) * SIDE, -(row + 0.5) * SIDE
        return self.frame.moved(x, y), Grid(CELLS + 2 * MARGIN, SPACING, (x, y))


CORE = (slice(MARGIN, MARGIN + CELLS), slice(MARGIN, MARGIN + CELLS))
