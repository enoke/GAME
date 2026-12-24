"""The shrine of the Zhang family in Xinpu: a hall with sharp ridges, two brick gables to the street and a wall with a gate between them."""

from __future__ import annotations

from dataclasses import replace

from shapely.geometry import Polygon

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from .county_xinpu_halls import COBBLE, PALE, _slab
from ._hsinchu_parts import tone

NAME = "新埔張氏家廟"
POSITION = (24.827235, 121.071219)
FACING = 192.0
FLOODLIGHT = 0.12
SOURCES = [H.OSM, N.SURVEY, N.photos("Xinpu Zhang Family Shrine", "front, gate and frieze")]
TILES = tone("#8b867b", 0.62)
LOOK = N.Look(wall=("plaster", tone("#d8d0c0")), base=("stone", N.STONE), end=N.TERRACOTTA, foot=0.8, tile=TILES, ridge=(PALE, tone("#c9b36a"), tone("#4f6a92")), crown=1.0, tail=0.9, frame=tone("#5a2a24"), post=tone("#6a2c28"), leaf=tone("#3a2420"))
YARD = (-12.8, 11.0, -13.8, 10.2)


def replaces(feature: dict) -> bool:
    return feature["kind"].startswith("building") and feature["tags"].get("name") == NAME


def amend(features: list[dict]) -> None:
    N.paved(features, "county_xinpu_zhang_hall", next(filter(replaces, features), None), (0.30, 1.49), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *YARD)])


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    return H.Placed(mesh, *frame.to_local(*POSITION), z, FACING)


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return [N.pad(ground, N.corners(at, *YARD), fade=2.5)]


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = _axes(frame, N.Fine(mesh, 1.6), N.level_of(ground, Polygon(N.corners(_axes(frame, Mesh()), YARD[0] + 0.2, YARD[1] - 0.2, YARD[2] + 0.2, YARD[3] - 0.2))) + 0.04)
    N.porch_hall(H.Placed(m, -0.95, -3.6, 0.0, 180.0), 22.6, 13.0, 10.6, 4.55, 2.35, LOOK, "張氏家廟", porch=2.8, floor=0.4, step=0.5, columns=4, reach=1.0)
    wing = replace(LOOK, wall=N.TERRACOTTA, base=COBBLE, foot=0.6, crown=0.2, tail=0.2, frame=tone("#4e3527"))
    N.wing(m, -12.2, -6.7, -12.9, -3.9, 1.0, 3.1, 1.5, wing, doors=2)
    N.wing(m, 4.7, 10.4, -12.9, -3.9, -1.0, 3.1, 1.5, wing, doors=2)
    _slab(m, -6.8, 4.8, -13.4, -3.6, tone("#aaa598"))
    N.yard_wall(m, -6.75, 4.75, -13.3, height=1.75, gate=2.4, tall=2.2, foot=0.4, base=("stone", N.STONE), body=N.TERRACOTTA, cap=tone("#a8866c"), lattice=False, frame=tone("#a88f7c"))
    apron = Polygon(N.corners(m, -12.0, 10.2, -26.0, -13.4))
    N.pave(mesh, ground, apron.difference(N.streets(features, apron)), tone("#bdb7a9"), "concrete")
    return mesh
