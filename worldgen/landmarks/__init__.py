"""Models of famous structures that map data alone cannot describe.

Each module in this package describes one landmark and offers:

    NAME = "東京鐵塔"
    POSITION = (35.65858, 139.74543)            latitude, longitude
    SOURCES = [{"source", "license", "credit", "url"}, ...]     what the measurements come from
    def replaces(feature: dict) -> bool         map features the model stands in for
    def build(frame, ground, features) -> Mesh  the model in local metres of the scene

Optional:

    def site(frame, ground, features) -> list[dict]    ground to level first, see terrain.level_sites
    def build_far(frame, ground, features) -> Mesh     a simple version for more than SWITCH metres away
    VIEW = ((lat, lon), (lat, lon))                    where to stand at the start, and what to look at
    FLOODLIGHT = 0.5                                   how strongly lamps light it up after dark, 0 to 1

ground(x, y) gives the height of the terrain in metres. The model is used in every
scene whose walkable terrain contains POSITION.
"""

from __future__ import annotations

import importlib
import pkgutil

from ..geo import LocalFrame


def inside(frame: LocalFrame, half: float) -> list:
    """Landmark modules whose position lies in the walkable square."""
    found = []
    for entry in pkgutil.iter_modules(__path__):
        module = importlib.import_module(f"{__name__}.{entry.name}")
        x, y = frame.to_local(*module.POSITION)
        if max(abs(x), abs(y)) < half - 100:
            found.append(module)
    return found
