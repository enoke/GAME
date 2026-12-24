"""五指山觀音寺 on the north side of 五指山, with its pagoda and the pond before it.

Outlines and heights come from the map and the national survey: a hall of 13 x 19 m, a broad house behind it, a low side wing,
and an eight-sided pagoda of 22 m. No photo could be found, so the fronts are those of a plain temple of this size.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon

from ..mesh import Mesh
from . import _county_mountains as M
from . import _county_south as S
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "五指山觀音寺"
POSITION = (24.64835, 121.09398)
REACH = 90.0
VIEW = ((24.64795, 121.09385), (24.64825, 121.09393))
SOURCES = [H.OSM, S.SURVEY]
FACING = 193.0
HALL, BACK, WING = (-3.4, -15.9, 13.0, 19.5), (5.0, 3.0, 23.7, 20.8), (-16.8, -12.2, 13.9, 17.0)  # middle of the front, width, depth
PAGODA, PAGODA_HEIGHT = (54.3, 3.3), 22.1
WALL, ORANGE, RED = tone("#d9c9a6"), tone("#c47a3c"), tone("#8f2f25")
COURT = [(-28, -36), (-12, -52), (10, -50), (16, -20), (-20, -12)]
claim = H.Claim()


def _plot(frame, place) -> H.Plot:
    x, y = frame.to_local(*POSITION)
    return H.Plot(float(x) + place[0], float(y) + place[1], FACING, *place[2:])


def _tower(frame) -> np.ndarray:
    return np.array(frame.to_local(*POSITION), float) + PAGODA


def amend(features: list[dict]) -> None:
    """The land cover data has wood up to the walls; a temple keeps the ground before its doors open."""
    M.clear(features, "county_wuzhi_guanyin_temple", {NAME: (-5.5, -5.0)}, [COURT])


def site(frame, ground, features) -> list[dict]:
    rings = [_plot(frame, place).ring(0.6) for place in (HALL, BACK, WING)]
    claim.set(*(Polygon(r) for r in rings), H.spot(*_tower(frame)).buffer(7.0))
    hall = _plot(frame, HALL)
    round_tower = np.asarray(H.spot(*_tower(frame)).buffer(7.5, 4).exterior.coords)[:-1]
    return [H.level(ground, S.area(hall, -26.0, 20.0, -9.0, 40.5), 5.0), H.level(ground, round_tower, 4.0)]


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["shape"] == "area" and (feature["tags"].get("name") == NAME or claim.holds(feature))


def _pagoda(mesh: Mesh, frame, ground) -> None:
    x, y = _tower(frame)
    z = float(ground(x, y))
    m = H.Placed(mesh, x, y, z, FACING)
    turned = H.Placed(mesh, x, y, z, FACING + 22.5)  # the corners of a turned body lie between the walls
    turn = np.pi / 8
    turned.lathe((0, 0, 0), [(5.6, -1.2), (5.6, 0.25), (0.0, 0.25)], "stone", tone("#a9a49a"), segments=8)
    floors, top = 7, PAGODA_HEIGHT - 3.0
    tall = top / floors
    for i in range(floors):
        r, z0 = 4.1 - 0.27 * i, 0.25 + i * tall
        side = 2 * r * np.tan(turn)
        for k in range(8):
            face = m.side(r * np.sin(k * np.pi / 4), -r * np.cos(k * np.pi / 4), -45.0 * k, z0)
            hole = H.arch(0.0, 0.0 if i == 0 and k == 0 else 0.7, side * 0.36, tall * (0.66 if i == 0 and k == 0 else 0.42))
            H.wall(face, (-side / 2, 0.0, side / 2, tall), [hole], "plaster", WALL, reveal=0.12, frame=RED)
        q = (r + 0.95) / np.cos(turn)
        turned.lathe((0, 0, z0 + tall - 0.28), [(r / np.cos(turn), -0.05), (q, 0.0), (q, 0.09), ((r - 0.25) / np.cos(turn), 0.62)], "roof_tiles", ORANGE, segments=8)
        for k in range(8):
            a = k * np.pi / 4 + turn
            c, s = np.cos(a), np.sin(a)
            m.beam((r * c / np.cos(turn), r * s / np.cos(turn), z0 + tall + 0.25), ((q + 0.12) * c, (q + 0.12) * s, z0 + tall - 0.12), 0.12, 0.12, "roof_tiles", RED, solid=False)
    m.lathe((0, 0, 0.25 + top), [(2.6, 0.0), (0.5, 1.2), (0.3, 1.3), (0.42, 1.6), (0.2, 1.85), (0.3, 2.15), (0.1, 2.4), (0.0, 2.75)], "gold", tone("#c09a45"), segments=12)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    hall = _plot(frame, HALL)
    front = S.area(hall, -5.0, 5.0, -7.0, -2.0)
    z = float(np.median(ground(front[:, 0], front[:, 1])))
    m = hall.placed(mesh, z + 0.35)
    H.hall(H.Placed(m, 0.0, 0.0, 0.0, 180.0), H.Hall(13.0, 19.4, eave=4.4, rise=2.6, bays=3, front="doors", name=NAME[3:], roof=ORANGE, lanterns=4, altar=True))
    S.paving(mesh, ground, Polygon(S.area(hall, -9.0, 14.0, -8.5, 0.0)), "stone", tone("#b1aca1"))
    H.burner(m, 0.0, -5.0, -0.35, 1.1)
    m = _plot(frame, BACK).placed(mesh, z + 0.3)
    w, d = BACK[2] / 2, BACK[3]
    H.block(m, -w, w, 0.0, d, -2.5, 0.0, "stone", tone("#a39c90"))
    rows = lambda xs: [H.opening(x, k, 1.7, 1.4) for x in xs for k in (1.0, 4.0)]
    S.room(m, -w, w, 0.0, d, 0.0, 6.0, "plaster", WALL, {"right": rows((-7, -3.5, 0, 3.5, 7)), "left": rows((-7, -3.5, 0, 3.5, 7)), "back": rows((-9, -4.5, 4.5, 9)) + [H.opening(0.0, 0.0, 2.4, 2.5)]}, frame=RED)
    H.plain_roof(m, -w - 0.8, w + 0.8, -0.8, d + 0.8, 6.0, 2.2, None, "roof_tiles", ORANGE, tone("#d8cfba"))
    m = _plot(frame, WING).placed(mesh, z + 0.25)
    w, d = WING[2] / 2, WING[3]
    H.block(m, -w, w, 0.0, d, -2.5, 0.0, "stone", tone("#a39c90"))
    S.room(m, -w, w, 0.0, d, 0.0, 3.2, "plaster", WALL, {"front": [H.opening(-4.0, 1.0, 2.0, 1.4), H.opening(0.0, 0.0, 2.2, 2.4), H.opening(4.0, 1.0, 2.0, 1.4)], "right": [H.opening(x, 1.0, 1.8, 1.4) for x in (-5, 0, 5)]}, frame=RED)
    H.plain_roof(m, -w - 0.7, w + 0.7, -0.9, d + 0.6, 3.2, 1.5, None, "roof_tiles", ORANGE, tone("#d8cfba"))
    _pagoda(mesh, frame, ground)
    return mesh


def trees(frame, features) -> list[dict]:
    m = _plot(frame, HALL).placed(Mesh(), 0.0)
    return H.plants(m, "pine", [(-11.0, -4.0), (-16.0, 2.0), (15.0, -14.0)], 7.0) + H.plants(m, "broadleaf", [(-26.0, 12.0), (-28.0, 24.0), (-30.0, -4.0)], 8.0)
