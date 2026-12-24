"""The house of Hsin Chih-ping, headmaster of Hsinchu High School: a Japanese wooden dwelling of 1922 in a gravel garden.

The outline comes from the map. Heights are estimated: free photos show the plinth, the boards and the garden only.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "辛志平校長故居"
POSITION = (24.80436, 120.97391)
SOURCES = [
    H.OSM,
    {"source": "Photos in Category:City-designated Monuments of Hsinchu (plinth, boards and garden, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:City-designated_Monuments_of_Hsinchu"},
]
BOARDS, POST, TILE = tone("#6b2620"), tone("#4a1c17"), tone("#55565a")
claim = H.Claim()


def _plan(frame, features) -> tuple[H.Plot, Polygon]:
    house = H.named(features, NAME, near=frame.to_local(*POSITION))
    return H.plot(house["points"], 180.0), Polygon(house["points"])


def site(frame, ground, features) -> list[dict]:
    plot, shape = _plan(frame, features)
    claim.set(shape.buffer(0.3))
    return [H.level(ground, plot.ring(4.0), 5.0)]


replaces = claim.holds


def _bodies(shape: Polygon) -> list[tuple]:
    """The house as rectangles (x0, x1, y0, y1): the long front part and the two wings behind it, read from the corners of the outline."""
    x0, y0, x1, _ = shape.bounds
    ys = np.unique(np.round(np.array(shape.exterior.coords)[:, 1], 1))
    rows = []
    for a, b in zip(ys, ys[1:]):
        strip = shape.intersection(Polygon([(x0, a), (x1, a), (x1, b), (x0, b)]))
        if b - a > 1.0:
            q = strip.bounds
            rows.append((q[0], q[2], y0, b))
    return rows


def _garden(m: H.Placed, shape: Polygon) -> None:
    x0, y0, x1, _ = shape.bounds
    H.block(m, x0 - 1.5, x1 + 2.5, y0 - 8.0, y0 - 1.0, -0.6, 0.03, "stone", tone("#b9b8b2"))
    H.block(m, x0 - 0.6, x1 + 0.6, y0 - 1.0, y0, -0.6, 0.12, "concrete", H.CONCRETE)
    dice = np.random.default_rng(1922)
    for x, y, r in ((x0 + 8.6, y0 - 5.2, 0.8), (x0 + 10.2, y0 - 4.6, 0.55), (x1 - 4.0, y0 - 3.4, 0.7), (x1 - 2.6, y0 - 3.8, 0.45), (x0 + 0.6, y0 - 3.0, 0.5)):
        t = np.linspace(0, 2 * np.pi, 7, endpoint=False)
        rings = [np.c_[x + r * k * (0.8 + 0.4 * dice.random(7)) * np.cos(t), y + r * k * 0.7 * (0.8 + 0.4 * dice.random(7)) * np.sin(t), np.full(7, z) + r * 0.2 * dice.random(7)] for k, z in ((1.0, -0.2), (0.95, r * 0.5), (0.5, r * 0.95))]
        i = np.arange(7)
        faces = np.concatenate([np.concatenate([np.c_[i, (i + 1) % 7, (i + 1) % 7 + 7], np.c_[i, (i + 1) % 7 + 7, i + 7]]) + 7 * k for k in (0, 1)] + [np.c_[np.full(5, 14), np.arange(15, 20), np.arange(16, 21)]])
        m.add(np.concatenate(rings), faces, "stone", tone("#8d9196"))


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    plot, shape = _plan(frame, features)
    m = plot.placed(mesh, H.levels(ground, plot.ring(2.0))[0])
    body = Polygon(m.local(*np.asarray(shape.exterior.coords)[:-1, :2].T))
    floor, eave = 0.62, 3.75
    H.slab(m, body, -0.8, floor - 0.12, "plaster", tone("#dcd8cd"))
    H.slab(m, body.buffer(0.06, join_style="mitre"), floor - 0.14, floor, "wood", POST)
    H.slab(m, body.buffer(-0.02), floor, eave, "wood", BOARDS)
    line = np.array(body.exterior.coords)[:, :2]
    if body.exterior.is_ccw is False:
        line = line[::-1]
    for a, b in zip(line, line[1:]):  # posts, glass sliding doors and white plaster under the eaves
        length = float(np.hypot(*(b - a)))
        turn = float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
        f = m.side(a[0], a[1], (360.0 - turn) % 360)
        n = max(1, round(length / 1.82))
        k = np.linspace(0, length, n + 1)
        H.blocks(f, [(x - 0.06, x + 0.06, -0.05, 0.02, floor, eave) for x in k], "wood", POST)
        H.block(f, 0.0, length, -0.03, 0.02, floor + 2.25, eave, "plaster", tone("#dcd8cd"), bottom=True, solid=False)
        H.blocks(f, [(0.0, length, -0.06, 0.02, z, z + 0.1) for z in (floor + 0.95, floor + 2.2)], "wood", POST, bottom=True, solid=False)
        for i, (p, q) in enumerate(zip(k, k[1:])):
            if (i + round(a[0])) % 3 != 2:
                H.glazing(f, H.opening((p + q) / 2, floor + 1.05, q - p - 0.14, 1.15), -0.035, (4, 3), POST, (0.10, 0.10, 0.09), 0.05, "wood")
    rects = [(x0 - 0.75, x1 + 0.75, y0 - 0.75, y1 + 0.75) for x0, x1, y0, y1 in _bodies(body)]
    H.joined_roof(m, rects, eave, 0.5, colour=TILE, soffit=("wood", tone("#6a5644")))
    # Entrance with its own small roof
    x = body.bounds[0] + 3.4
    H.block(m, x - 1.0, x + 1.0, -1.1, 0.02, floor + 0.0, floor + 0.02, "wood", POST, solid=False)
    H.stairs(m, x - 1.0, x + 1.0, 0.0, 0.0, floor, "stone", H.GRANITE, 0.3, 0.17)
    H.block(m, x - 0.9, x + 0.9, -0.08, 0.0, floor, floor + 2.1, "wood", tone("#7a4a34"))
    H.sign(m, NAME, x, -0.09, floor + 2.3, 0.22, tone("#3a2018"), depth=0.02)
    H.plain_roof(m, x - 1.5, x + 1.5, -1.6, 0.6, floor + 2.75, 0.55, colour=TILE)
    for k in (-1.3, 1.3):
        H.block(m, x + k - 0.06, x + k + 0.06, -1.4, -1.28, -0.3, floor + 2.7, "wood", POST)
    _garden(m, body)
    return mesh


def trees(frame, features) -> list[dict]:
    plot, _ = _plan(frame, features)
    m = plot.placed(Mesh(), 0.0)
    w = plot.width / 2
    return H.plants(m, "pine", [(-w + 1.0, -9.5), (w - 2.0, -9.0)], 5.0) + H.plants(m, "shrub", [(x, -9.6) for x in np.arange(-w + 3.0, w - 3.0, 2.2)], 1.2) + H.plants(m, "broadleaf", [(w + 6.0, 6.0), (w + 6.0, 16.0)], 8.0)
