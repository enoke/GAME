"""The house of the Liu family at Shangfangliao in Xinpu, called 雙堂屋: two halls behind each other with a court between them, long wings to both sides of a yard of stone slabs."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..geo import LocalFrame
from ..mesh import Mesh
from . import _county_north as N
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "上枋寮劉宅（雙堂屋）"
POSITION = (24.837935, 121.049385)
FACING = 220.0
VIEW = ((24.837760, 121.049215), (24.837935, 121.049385))
FLOODLIGHT = 0.15
SOURCES = [
    H.OSM, N.SURVEY,
    {"source": "上枋寮劉宅：1781 年始建，縣定古蹟；兩堂、兩側多排橫屋、門廳與正廳之間的天井", "license": "facts only", "credit": "文化部文化資產局 國家文化資產網", "url": "https://nchdb.boch.gov.tw/"},
    N.photos("Shangfangliao Liu Family House", "front hall, yard, wings, court and a view from above"),
]
SLABS, TILES = tone("#9c9c97"), tone("#a85a40", 0.6)
RIDGE = (N.OLD_TILE, tone("#8f9aa8"), tone("#5e6166"))
LOOK = N.Look(wall=N.TERRACOTTA, base=("stone", tone("#a3a39c")), foot=0.75, tile=TILES, ridge=RIDGE, crown=1.05, tail=0.95, frame=N.STONE, post=tone("#a9aaa6"))
WING = N.Look(wall=("plaster", N.WHITE), base=("cobble", tone("#a99a80")), end=N.TERRACOTTA, foot=0.6, tile=TILES, ridge=RIDGE, crown=0.12, tail=0.15, frame=tone("#4e3527"), leaf=tone("#51301f"))
WINGS = [(-16.0, -9.0, -15.5, 2.3, 1.0), (-24.0, -17.2, -15.4, 13.0, 1.0), (9.0, 16.0, -16.0, 2.3, -1.0), (17.2, 24.2, -16.0, 8.4, -1.0), (25.4, 31.8, -16.0, 8.4, -1.0)]  # x0, x1, y0, y1, side of the court

LEVEL = (-25.5, 33.5, -19.5, 25.5)


def replaces(feature: dict) -> bool:
    return feature["kind"].startswith("building") and feature["tags"].get("name") == "上枋寮劉宅(雙堂屋)"


def amend(features: list[dict]) -> None:
    N.paved(features, "county_liu_twin_halls", next(filter(replaces, features), None), (-1.05, 0.21), lambda: [N.corners(_axes(LocalFrame(*POSITION), Mesh()), *LEVEL)])


def _axes(frame, mesh: Mesh, z: float = 0.0) -> H.Placed:
    """x to the right from the middle of the front hall, y inward; the front hall begins at y = 2.4."""
    return H.Placed(mesh, *frame.to_local(24.8379460, 121.0493147), z, FACING)


def _level(frame, ground) -> float:
    p = _axes(frame, Mesh()).world([(x, -14.0, 0) for x in np.linspace(-9, 9, 10)])[:, :2]
    return float(np.median(ground(*p.T)))


def site(frame, ground, features) -> list[dict]:
    at = _axes(frame, Mesh())
    return [N.pad(ground, N.corners(at, *LEVEL), _level(frame, ground))]


def _frieze(m: H.Placed, x: float, y: float, z: float, width: float) -> None:
    """The white field with its painted scroll under the eave of a side room."""
    H.panel(m, H.opening(x, z, width, 0.62), y - 0.02, "plaster", N.WHITE, depth=0.02, solid=False)
    H.panel(m, H.opening(x, z + 0.2, width * 0.92, 0.26), y - 0.04, "plaster", tone("#4f7fa0"), solid=False)
    H.panel(m, H.opening(x, z + 0.27, width * 0.36, 0.12), y - 0.05, "plaster", tone("#4a2a20"), solid=False)


def _front(m: H.Placed) -> None:
    at = H.Placed(m, 0.0, 2.4, 0.0, 180.0)
    N.porch_hall(at, 13.5, 5.6, 5.4, 3.75, 1.75, LOOK, "鐵漢家聲", porch=0.95, step=0.2, floor=0.32, opened=True, altar=False, board=tone("#5a201c"), columns=0, reach=0.8)
    for s, words in ((-1, "雨甘風和"), (1, "茂松苞竹")):
        x = s * 4.7
        _frieze(at, x, 0.25, 2.98, 3.2)
        H.panel(at, H.opening(x, 2.62, 1.25, 0.32), 0.21, "brick", tone("#a5583c"), solid=False)
        H.sign(at, words, x, 0.21, 2.69, 0.2, tone("#2a2320"), depth=0.01)
        H.blocks(at, [(s * 6.6 - 0.24, s * 6.6 + 0.24, 0.0, 0.3, 0.32, 1.15), (s * 2.75 - 0.22, s * 2.75 + 0.22, 0.0, 0.3, 0.32, 1.15)], "stone", N.STONE)
        H.blocks(at, [(s * 6.6 - 0.2, s * 6.6 + 0.2, 0.04, 0.3, 1.15, 3.5), (s * 2.75 - 0.18, s * 2.75 + 0.18, 0.04, 0.3, 1.15, 3.7)], *N.TERRACOTTA)
        H.panel(at, H.opening(s * 1.17, 0.95, 0.32, 1.85), 0.86, "wood", tone("#3a3a78"), solid=False)
    H.burner(at, 1.75, -0.4, 0.32, 0.42)


def _links(m: H.Placed) -> None:
    """Lower rooms that join the front hall to the wings, each with a red door to the yard."""
    for s in (-1, 1):
        at = H.Placed(m, s * 11.3, 2.7, 0.0, 180.0)
        door = -s * 3.2
        N.house(at, 9.0, 4.9, 3.05, 1.35, N.Look(wall=N.TERRACOTTA, base=("stone", tone("#a3a39c")), foot=0.5, tile=TILES, ridge=RIDGE, crown=0.0, frame=N.STONE, leaf=tone("#93303a")), [(door, 0.0, 1.0, 2.05, "door"), (s * 2.6, 0.95, 0.9, 1.0, "bars")], floor=0.22, plain=True, over=0.4)
        H.panel(at, H.opening(door, 2.4, 1.7, 0.3), -0.02, "brick", tone("#a5583c"), solid=False)
        H.sign(at, "青藜居舍"[::-1], door, -0.02, 2.45, 0.22, tone("#2a2320"), depth=0.01)


def _court(m: H.Placed) -> None:
    """Between the halls: paving one step down, a covered way on brick posts at each side with a white wall behind."""
    H.block(m, -6.75, 6.75, 7.9, 15.2, -1.0, 0.10, "stone", SLABS)
    for s in (-1, 1):
        a, b = sorted((s * 4.5, s * 6.75))
        H.block(m, a, b, 7.9, 15.2, -1.0, 0.3, "stone", tone("#b0694c"))
        a, b = sorted((s * 6.5, s * 6.75))
        H.block(m, a, b, 7.9, 15.2, 0.3, 2.9, "plaster", N.WHITE)
        H.blocks(m, [(s * 4.75 - 0.17, s * 4.75 + 0.17, y - 0.17, y + 0.17, 0.3, 2.75) for y in (8.9, 11.5, 14.1)], *N.TERRACOTTA)
        m.beam((s * 4.75, 7.9, 2.72), (s * 4.75, 15.2, 2.72), 0.18, 0.26, "wood", tone("#4a2a20"))
        at = m.side(4.3, 8.0, 270.0) if s < 0 else m.side(-4.3, 15.1, 90.0)
        at = H.Placed(m, s * 4.35, 11.55, 0.0, 180.0 + (270.0 if s < 0 else 90.0))
        H.gable_roof(at, -3.7, 3.7, 0.0, 2.7, 2.85, 0.75, TILES, crown=0.0, tail=0.05, ridge_height=0.26, gable=None, decorated=False, colours=RIDGE)


def _main(m: H.Placed) -> None:
    at = H.Placed(m, 0.0, 15.1, 0.0, 180.0)
    look = N.Look(**{**LOOK.__dict__, "wall": ("plaster", N.WHITE), "base": ("stone", tone("#8f8f88")), "crown": 0.45, "tail": 0.4, "foot": 1.5, "leaf": tone("#3a2620")})
    N.porch_hall(at, 13.5, 9.5, 7.6, 4.1, 2.1, look, "藜照堂", porch=2.6, step=0.25, floor=0.42, board=tone("#8c2018"), columns=2, reach=0.8)


def _back(m: H.Placed) -> None:
    """Rooms to both sides of the main hall and between the wings."""
    plain = N.Look(wall=N.TERRACOTTA, base=("cobble", tone("#a99a80")), foot=0.6, tile=TILES, ridge=RIDGE, crown=0.1, tail=0.1, leaf=WING.leaf)
    for x, w, y, d in ((-11.6, 9.2, 15.0, 9.2), (15.2, 16.4, 12.4, 10.6)):
        N.house(H.Placed(m, x, y, 0.0, 180.0), w, d, 3.1, 1.9, plain, [(0.0, 0.0, 1.1, 2.1, "door"), (-w * 0.28, 0.95, 0.9, 1.0, "bars"), (w * 0.28, 0.95, 0.9, 1.0, "bars")], plain=True)
    for x, y in ((-16.6, -14.2), (16.6, -14.4), (24.8, -14.4)):  # lanes between two wings are shut by a door under a small roof
        at = H.Placed(m, x, y, 0.0, 180.0)
        H.blocks(at, [(-0.62, 0.62, 0.0, 0.3, 2.2, 2.65), (-0.62, -0.48, 0.0, 0.3, 0.0, 2.2), (0.48, 0.62, 0.0, 0.3, 0.0, 2.2)], *N.TERRACOTTA, bottom=True)
        H.panel(at, H.opening(0.0, 0.0, 0.96, 2.2), 0.14, "wood", tone("#7d2f2c"), depth=0.04, back=True)
        N.coping(at, -0.7, 0.7, -0.35, 0.65, 2.65, TILES)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    m = _axes(frame, N.Fine(mesh, 1.6), _level(frame, ground) + 0.06)
    _front(m)
    _links(m)
    _court(m)
    _main(m)
    _back(m)
    for x0, x1, y0, y1, opens in WINGS:
        N.wing(m, x0, x1, y0, y1, opens, 2.75, 1.95, WING, doors=round((y1 - y0) / 4.4))
    # The yard: grey slabs with a red brick border along the wings, its inner half one step up
    brick = tone("#b0694c")
    H.block(m, -7.0, 7.0, -9.0, 2.4, -1.0, 0.16, "stone", SLABS)
    H.block(m, -7.15, 7.15, -9.2, -8.9, -1.0, 0.17, "stone", tone("#8f8f88"))
    for s in (-1, 1):
        a, b = sorted((s * 7.0, s * 9.05))
        H.block(m, a, b, -18.0, 2.75, -1.0, 0.10, "brick", brick)
    yard = Polygon(N.corners(m, -7.0, 7.0, -19.0, -9.0))
    border = Polygon(N.corners(m, -25.0, 33.0, -19.0, -9.0)).difference(yard.buffer(2.05, cap_style="square", join_style="mitre"))
    taken = N.streets(features, yard.buffer(40))
    N.pave(mesh, ground, yard.difference(taken), SLABS, lift=0.05)
    N.pave(mesh, ground, border.difference(taken), brick, "brick", lift=0.05)
    return mesh


def trees(frame, features) -> list[dict]:
    """The grove on the slope behind the house."""
    rng = np.random.default_rng(11)
    spots = np.c_[rng.uniform(-24, 34, 34), rng.uniform(30, 46, 34)]
    return H.plants(_axes(frame, Mesh()), "broadleaf", [tuple(p) for p in spots[:20]], 9.0) + H.plants(_axes(frame, Mesh()), "bamboo", [tuple(p) for p in spots[20:]], 8.0)
