"""Haishan fishing harbour in Xiangshan: a small basin with quays, bollards and boats. Outlines come from the map, the height of the quay from the terrain."""

from __future__ import annotations

from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _coast as C

NAME = "海山漁港"
POSITION = (24.76465, 120.90341)
SOURCES = [{**C.MAP, "url": "https://www.openstreetmap.org/way/92375437"}]
_kept: dict = {}


def _basin(features) -> Polygon | None:
    found = [f for f in C.named(features, NAME, "natural") if f["shape"] == "area"]
    return C.polygon(found[0]) if found else None


def amend(features) -> None:
    """The sheds around the harbour are low, white and flat."""
    basin = _basin(features)
    if basin is None:
        return
    port = basin.buffer(180)
    for f in features:
        if f["kind"] == "building" and f["shape"] == "area" and "building:levels" not in f["tags"] and port.contains(C.polygon(f)):
            f["tags"] |= {"building:levels": "1" if C.polygon(f).area < 500 else "2", "building:colour": "#e4e4de", "roof:shape": "flat"}


def replaces(feature: dict) -> bool:
    return False


def site(frame, ground, features) -> list[dict]:
    _kept.clear()
    basin = _basin(features)
    edges = C.quays(basin, ground) if basin is not None else []
    if not edges:
        return []
    _kept["quay"] = C.quay_level(edges, ground)
    return C.quay_site(basin, edges, _kept["quay"])


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    basin = _basin(features)
    edges = C.quays(basin, ground) if basin is not None else []
    if edges:
        C.quay_walls(mesh, basin, edges, _kept.get("quay") or C.quay_level(edges, ground), Polygon(), seed=11, berths=0.45)
    return mesh
