"""樹杞林文化館 in Zhudong, the town's culture hall next to the tennis courts.

The outline and the height come from the national survey of buildings: a body of 24 x 25 m whose front to the north has two bays with cut corners,
and a narrow wing for the stairs on the west side. No photo of the front could be found, so windows, colours and doors are a plain guess.
"""

from __future__ import annotations

from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "樹杞林文化館"
POSITION = (24.73541, 121.09480)
SOURCES = [H.OSM, S.SURVEY]
FACING = 0.4
WIDTH, DEPTH, HEIGHT = 24.0, 24.5, 16.9
WING, WING_DEPTH = 7.1, 33.0
FLOOR = 4.0
TILE, BAND, FRAME = tone("#c9b8a2"), tone("#8d5a48"), tone("#6c7072")
claim = H.Claim()


def _plot(frame) -> H.Plot:
    """The main body: the middle of its front, between the two bays."""
    x, y = frame.to_local(*POSITION)
    return H.Plot(float(x) - 3.1, float(y) + 15.8, FACING, WIDTH, DEPTH)


def site(frame, ground, features) -> list[dict]:
    plot = _plot(frame)
    claim.set(Polygon(S.area(plot, -WIDTH / 2, WIDTH / 2 + WING, 0.0, WING_DEPTH)))
    return [H.level(ground, S.area(plot, -WIDTH / 2 - 2, WIDTH / 2 + WING + 2, -9.0, WING_DEPTH + 1), 5.0)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["shape"] == "area" and (feature["tags"].get("name") == NAME or claim.holds(feature))


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot = _plot(frame)
    z, low = S.floor(ground, plot)
    m = plot.placed(mesh, z + 0.3)
    foot = low - z - 1.0
    w = WIDTH / 2
    front = [(w, 0), (w - 2.9, 0), (w - 4.6, 1.6), (w - 4.7, 2.7), (-w + 5.0, 2.7), (-w + 4.9, 1.6), (-w + 3.2, 0), (-w, 0)]
    body = Polygon([(-w, DEPTH), (w, DEPTH), *front])
    wing = Polygon([(w, 0), (w + WING, 0), (w + WING, WING_DEPTH), (w, WING_DEPTH)])  # seen from the front the west side is on the right
    H.slab(m, body.union(wing), foot, 0.02, "stone", tone("#96918a"))
    H.slab(m, body.buffer(-0.3), 0.0, HEIGHT - 0.9, "stone", TILE, top="concrete", top_colour=tone("#8f8b82"))  # behind the walls, so that no light falls through the corners
    windows = lambda xs, wide: [H.opening(x, k * FLOOR + 1.0, wide, 1.8) for x in xs for k in range(4)]
    look = {"reveal": 0.2, "trim": 0.0, "frame": FRAME, "bars": (2, 2)}
    for x in (w - 1.55, -w + 1.55):
        H.wall(m.side(x, 0, 0.0), (-1.55, 0, 1.55, HEIGHT), windows([0.0], 1.7), "stone", TILE, **look)
    for a, b in zip(front[1:3] + front[4:6], front[2:4] + front[5:7]):
        length = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
        at, _ = H.between(m, b, a)
        H.blocks(at, [(0.0, length, -0.25, 0.0, 0.0, HEIGHT)], "stone", TILE)
    middle = m.side(0.1, 2.7, 0.0)
    doors = [H.opening(x, 0.02, 2.2, 2.7) for x in (-2.6, 0.0, 2.6)]
    H.wall(middle, (-w + 4.8, 0, w - 4.7, HEIGHT), doors + [H.opening(x, k * FLOOR + 0.9, 3.6, 2.1) for x in (-4.4, 0.0, 4.4) for k in (1, 2, 3)], "stone", TILE, reveal=0.25, frame=FRAME, bars=(4, 2))
    H.wall(m.side(-w, DEPTH / 2, 90.0), (-DEPTH / 2, 0, DEPTH / 2, HEIGHT), windows((-9, -5.4, -1.8, 1.8, 5.4, 9), 2.2), "stone", TILE, **look)
    H.wall(m.side(0, DEPTH, 180.0), (-w, 0, w, HEIGHT), windows((-9, -5.4, -1.8, 1.8, 5.4, 9), 2.2), "stone", TILE, **look)
    H.wall(m.side(w + WING / 2, 0, 0.0), (-WING / 2, 0, WING / 2, HEIGHT + 0.2), windows([0.0], 2.6), "stone", BAND, **look)
    H.wall(m.side(w + WING, WING_DEPTH / 2, 270.0), (-WING_DEPTH / 2, 0, WING_DEPTH / 2, HEIGHT + 0.2), windows((-13, -9, -5, 5, 9, 13), 1.8), "stone", BAND, **look)
    H.wall(m.side(w + WING / 2, WING_DEPTH, 180.0), (-WING / 2, 0, WING / 2, HEIGHT + 0.2), windows([0.0], 2.6), "stone", BAND, **look)
    H.wall(m.side(w, (DEPTH + WING_DEPTH) / 2, 90.0), (-(WING_DEPTH - DEPTH) / 2, 0, (WING_DEPTH - DEPTH) / 2, HEIGHT + 0.2), [], "stone", BAND, **look)
    H.slab(m, wing.buffer(-0.05), HEIGHT - 0.8, HEIGHT - 0.7, "concrete", tone("#8f8b82"))
    # A roof over the doors with the name on its edge, and two steps
    H.block(m, -w + 4.9, w - 4.7, -1.6, 2.7, 3.15, 3.95, "stone", BAND, bottom=True)
    H.blocks(m, [(x - 0.25, x + 0.25, -1.3, -0.8, foot, 3.15) for x in (-w + 5.6, w - 5.4)], "stone", TILE)
    S.letters(m, NAME, 0.1, -1.62, 3.27, 0.52, tone("#e8dfc8", 0.9), width=6.4)
    H.block(m, -w + 4.9, w - 4.7, -1.9, 2.7, foot, 0.02, "stone", tone("#a9a49a"))
    H.block(m, -w + 4.5, w - 4.3, -2.3, 0.0, foot, -0.14, "stone", tone("#a9a49a"))
    S.paving(mesh, ground, Polygon(S.area(plot, -WIDTH / 2, WIDTH / 2 + WING, -9.0, 0.0)), "cobble", tone("#a8a59c"))
    return mesh


def trees(frame, features) -> list[dict]:
    m = _plot(frame).placed(Mesh(), 0.0)
    return [{"species": "broadleaf", "x": float(p[0]), "y": float(p[1]), "height": 6.0} for p in m.world([(x, -7.0, 0) for x in (-11, -6, 7, 13)])]
