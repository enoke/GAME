"""The police post of Baishi on the Syakaro trail, 1,630 m: the only one of the old guard line whose timber house still stands.

Plan estimated from the little that the trees leave free on the aerial picture, front from a photo: a wing whose
gable with the police badge looks to the yard, and a longer and lower wing to its right.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "白石駐在所"
POSITION = (24.553440, 121.219650)
VIEW = ((24.553460, 121.219590), (24.553330, 121.219660))
REACH = 45.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "白石駐在所：1922 年設置，原名薩克亞金，戰後改為派出所，沿線唯一保有廳舍外觀者；海拔約 1,630 公尺", "license": "facts only", "credit": "農業部", "url": "https://www.moa.gov.tw/ws.php?id=2517160"},
    {"source": "正面照片（只用於比對）", "license": "facts only", "credit": "gofunit.com", "url": "https://gofunit.com/%e9%9c%9e%e5%96%80%e7%be%85%e5%8f%a4%e9%81%93/"},
]
MAIN, WING = (0.0, -18.5, 325.0, 7.6, 10.0), (-8.6, -26.6, 325.0, 13.0, 6.4)  # middle, front, width, depth
YARD = [(-16, -14), (-13, 0), (-2, 4), (8, -6), (12, -16), (4, -28), (-10, -34), (-18, -30)]
ANCHORS = {"白石警官駐在所舊址": (7.7, 9.6)}
BOARDS, TRIM, TIN = H.tone("#5e4c42", 0.6), H.tone("#443730", 0.6), H.tone("#6c8285", 0.6)


def amend(features) -> None:
    M.clear(features, "county_baishi_post", ANCHORS, [YARD])


def site(frame, ground, features) -> list[dict]:
    ox, oy = frame.to_local(*POSITION)
    return [H.level(ground, [(ox + x, oy + y) for x, y in YARD], 6.0)]


def replaces(feature: dict) -> bool:
    return False


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    base = ("concrete", H.tone("#8f8f8a"))
    white = H.tone("#d7d5cc")
    # The gabled hall: open porch between posts, the office behind it
    x, y, facing, width, depth = MAIN
    d = np.array([np.sin(np.radians(facing)), np.cos(np.radians(facing))])
    porch = 1.9
    m = M.lodge(mesh, ground, ox + x - d[0] * porch / 2, oy + y - d[1] * porch / 2, facing, width, depth - porch, 3.1, 0.42, "gable", ("roof_metal", TIN), ("wood", BOARDS), trim=TRIM, overhang=0.5, frame=H.tone("#8b8378"), base=base, panes=(1.4, 1.5))
    w = width / 2
    H.block(m, -w, w, -porch, 0.0, -1.0, 0.0, *base)
    top = M.pitched(m, -w - 0.5, w + 0.5, -porch - 0.6, -0.4, 3.1 - 0.5 * 0.42 + 0.1, 0.42, "y", "roof_metal", TIN, under=TRIM)
    H.panel(m, Polygon([(-w, 2.75), (w, 2.75), (w, 3.1), (0, top - 0.3), (-w, 3.1)]), -porch, "wood", BOARDS, depth=0.12, back=True)
    for z in np.arange(3.0, top - 0.4, 0.22):
        reach = min(w, (top - 0.3 - z) / 0.42)
        H.block(m, -reach, reach, -porch - 0.03, -porch, z, z + 0.03, "wood", TRIM, solid=False)
    badge = 3.62
    H.panel(m, H.disc(0.0, badge, 0.27, 16), -porch - 0.05, "painted_metal", white, depth=0.05)
    H.panel(m, H.disc(0.0, badge, 0.17, 16), -porch - 0.06, "painted_metal", H.tone("#23304e"), solid=False)
    H.panel(m, H.disc(0.0, badge, 0.09, 12), -porch - 0.07, "painted_metal", white, solid=False)
    for s in (-w + 0.1, -1.25, 1.25, w - 0.1):
        H.block(m, s - 0.1, s + 0.1, -porch, -porch + 0.2, 0.0, 2.8, "wood", TRIM)
    for s in (-1, 1):  # breast walls beside the entrance: grey plinth with a white band
        x0, x1 = sorted((s * 1.35, s * (w - 0.2)))
        H.block(m, x0, x1, -porch + 0.04, -porch + 0.16, 0.0, 0.62, "concrete", H.tone("#7e8584"))
        H.block(m, x0, x1, -porch + 0.02, -porch + 0.18, 0.62, 0.8, "wood", white, bottom=True)
    # The long lower wing, its eaves towards the yard
    x, y, facing, width, depth = WING
    M.lodge(mesh, ground, ox + x, oy + y, facing, width, depth, 2.5, 0.36, "gable", ("roof_metal", TIN), ("wood", BOARDS), trim=TRIM, overhang=0.6, door=3.0, frame=H.tone("#8b8378"), base=base)
    M.board(mesh, ground, ox - 1.0, oy - 4.5, facing, ["白石駐在所", "海拔 1630 公尺"], width=1.3, height=0.55, foot=0.6)
    return mesh


def trees(frame, features) -> list[dict]:
    """Maples and cherries around the yard."""
    ox, oy = frame.to_local(*POSITION)
    taken = unary_union([M.outline(ox + p[0], oy + p[1], *p[2:]) for p in (MAIN, WING)] + [Polygon([(ox + x, oy + y) for x, y in ((-10, -2), (2, 0), (6, -10), (-2, -16), (-14, -18))])])
    return M.scattered(frame, features, POSITION, [YARD], taken, (("sweetgum", 3, 9, 14), ("cherry", 2, 4, 7)), 9, 3, room=1.5)
