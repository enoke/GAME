"""Local metric coordinates around the centre of a scene.

x points east and y points north, in metres. Row 0 of every grid is the northern
edge, which matches Godot, where -Z is north.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from pyproj import CRS, Transformer
from rasterio.transform import Affine


@dataclass(frozen=True)
class Grid:
    size: int
    spacing: float
    origin: tuple[float, float] = (0.0, 0.0)  # where the centre lies in a larger region, so that random patterns continue in the next square

    @property
    def half(self) -> float:
        """Distance from the centre to the western and northern edge."""
        return (self.size // 2) * self.spacing

    @property
    def transform(self) -> Affine:
        """Pixel centres sit on the vertices, so the corner is half a cell out."""
        s = self.spacing
        return Affine(s, 0, -self.half - s / 2, 0, -s, self.half + s / 2)

    def x(self) -> np.ndarray:
        return -self.half + self.spacing * np.arange(self.size)

    def y(self) -> np.ndarray:
        return self.half - self.spacing * np.arange(self.size)

    def index(self, x, y):
        """Fractional (row, column) of a local position."""
        return (self.half - np.asarray(y)) / self.spacing, (np.asarray(x) + self.half) / self.spacing


class LocalFrame:
    def __init__(self, lat: float, lon: float, shift: tuple[float, float] = (0.0, 0.0)):
        """shift moves the centre by metres without turning the axes, so squares of one region fit together exactly."""
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f"not a valid position: {lat}, {lon}")
        self.base, self.shift = (lat, lon), shift
        self.crs = CRS.from_proj4(f"+proj=tmerc +lat_0={lat} +lon_0={lon} +k=1 +x_0={-shift[0]} +y_0={-shift[1]} +ellps=WGS84 +units=m +no_defs")
        self._to = Transformer.from_crs("EPSG:4326", self.crs, always_xy=True)
        self._from = Transformer.from_crs(self.crs, "EPSG:4326", always_xy=True)
        self.lat, self.lon = self.to_latlon(0.0, 0.0) if shift != (0.0, 0.0) else (lat, lon)

    def moved(self, x: float, y: float) -> LocalFrame:
        """The same frame with its centre at x, y."""
        return LocalFrame(*self.base, (self.shift[0] + x, self.shift[1] + y))

    def to_local(self, lat, lon):
        return self._to.transform(lon, lat)

    def to_latlon(self, x, y):
        lon, lat = self._from.transform(x, y)
        return lat, lon

    def bounds(self, half: float, steps: int = 9) -> tuple[float, float, float, float]:
        """West, south, east, north of a square around the centre."""
        t = np.linspace(-half, half, steps)
        gx, gy = np.meshgrid(t, t)
        lat, lon = self.to_latlon(gx.ravel(), gy.ravel())
        return float(np.min(lon)), float(np.min(lat)), float(np.max(lon)), float(np.max(lat))
