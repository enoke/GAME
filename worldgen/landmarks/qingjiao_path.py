"""清交小徑: the way on foot between 國立清華大學 and 國立陽明交通大學, with its footbridge over a small gully.

People of 清華 call it 清交小徑, those of 交大 交清小徑, and each side has put up its own name. The way starts at the
crossroads of the dormitories (齋群一路), passes the wood and the bridge, and ends at 環校道路 inside 交大. A second
way, 時雨小徑, leaves the dormitories further west and comes out north of the running track of 交大.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from ..mesh import Mesh
from .nthu import kit as K

NAME = "清交小徑"
POSITION = (24.79047, 120.99559)
SOURCES = [
    {"source": "清交小徑: course of the paths and place of the bridge", "license": "ODbL 1.0", "credit": "OpenStreetMap contributors", "url": "https://www.openstreetmap.org/"},
    {"source": "清交小徑: photographs, looked at for the bridge, its rails, lamps and the words on the signs", "license": "see the file pages", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:National_Tsing_Hua_University"},
    {"source": "Aerial photograph 2024, looked at for the course under the trees", "license": "government open data", "credit": "內政部國土測繪中心", "url": "https://maps.nlsc.gov.tw/"},
]

# Campus metres, read from the map. The first point lies on the crossroads between 仁齋, 信齋 and 碩齋.
WOOD = [(173.3, 81.2), (168, 69), (165, 62), (152, 50), (146, 44), (138, 39), (126, 32), (108.6, 21.8), (107.3, 5.3)]
BRIDGE = [(107.3, 5.3), (112.1, -12.0)]
ROAD = [(112.1, -12.0), (102, -35), (89, -48), (88, -99), (87, -111)]
WESTERN = [(-16.3, -33.6), (-13.0, -38.3), (-6.3, -45.4), (-1.9, -53.2), (1.5, -59.4), (4.0, -71.8), (5.3, -77.6), (5.1, -82.9)]
# Estimated from photographs, where people stand on the bridge.
CLEAR, KERB, KERB_HEIGHT, RAIL, GULLY = 2.0, 0.22, 0.22, 1.10, 1.5
LIFT, BARS, PATH_WIDTH = 0.06, 0.13, 3.0
SLATE = (0.040, 0.046, 0.058)
NAMES = ("清交小徑", "交清小徑")


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and feature["shape"] == "line" and feature["tags"].get("name") in NAMES and feature["tags"].get("bridge") not in (None, "no")


def amend(features: list[dict]) -> None:
    """Only the southern of the two pieces that the map calls a bridge is one; the northern lies on the ground.

    The way through the wood is a path and no road. A paved floor below my surfaces keeps ferns from growing through them.
    """
    pieces = [f for f in features if replaces(f)]
    if not pieces or any(f["tags"].get(K.FLOOR) == NAME for f in features):
        return
    foot = max(pieces, key=lambda f: max(p[1] for p in f["points"]))
    if len(pieces) > 1:
        foot["tags"].pop("bridge")
    top = np.array(max(foot["points"], key=lambda p: p[1])[:2])
    walked = [foot]
    for f in features:
        if f["kind"] != "highway" or f["shape"] != "line":
            continue
        ends = np.array([f["points"][0][:2], f["points"][-1][:2]])
        if f["type"] == "service" and "name" not in f["tags"] and np.hypot(*(ends - top).T).min() < 1.0:
            f["type"] = "footway"
            walked.append(f)
        elif f["tags"].get("name") == "時雨小徑" and np.hypot(*(ends - top).T).min() < 160 or f["tags"].get("name") in NAMES and f["type"] == "track":
            walked.append(f)
    for f in walked:
        f["tags"]["surface"] = "paving_stones"
        K.floor(features, NAME, K.LineString([p[:2] for p in f["points"]]).buffer(PATH_WIDTH / 2 + 0.6, cap_style="flat"))


def _bridge() -> tuple:
    """Northern end, length, direction to the south and direction to the east."""
    a, b = np.array(BRIDGE)
    length = float(np.hypot(*(b - a)))
    u = (b - a) / length
    return a, length, u, np.array([-u[1], u[0]])


def _spot(along: float, east: float) -> np.ndarray:
    a, _, u, e = _bridge()
    return a + u * along + e * east


def site(frame, ground, features) -> list[dict]:
    """The gully is too narrow for terrain data with 20 m between its points. It ends before the land of 交大 begins."""
    m = K.Campus(frame, ground)
    ring = [_spot(s, t) for s, t in ((6.9, -11), (6.4, -5), (6.6, 0), (6.4, 5), (6.9, 12), (9.0, 12), (9.4, 5), (9.4, 0), (9.4, -5), (9.0, -11))]
    deck = (m.at(*BRIDGE[0]) + m.at(*BRIDGE[1])) / 2
    return [{"ring": m.scene(ring).tolist(), "height": deck - GULLY, "fade": 4.5}]


@lru_cache(1)
def _bar() -> Mesh:
    m = Mesh()
    m.lathe((0, 0, 0.10), [(0.011, 0), (0.011, 0.97)], "painted_metal", K.STEEL, segments=6)
    return m


def _railing(m: K.Campus, line, foot) -> None:
    """Upright bars of stainless steel below a round handrail. The handrail stops the player."""
    line = np.asarray(line, float)
    fine = K.along(line, 0.5)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(line, axis=0).T))])
    z = np.interp(np.linspace(0, run[-1], len(fine)), run, foot)
    K.tube(m, np.c_[line, np.asarray(foot) + RAIL], 0.03, "painted_metal", K.STEEL, solid=True)
    K.tube(m, np.c_[line, np.asarray(foot) + 0.10], 0.018, "painted_metal", K.STEEL)
    for s in np.linspace(0, run[-1], max(2, int(round(run[-1] / 1.9)) + 1)):
        x, y, base = (np.interp(s, np.linspace(0, run[-1], len(fine)), v) for v in (*fine.T, z))
        m.lathe((x, y, base - 0.25), [(0.028, 0), (0.028, 0.25 + RAIL)], "painted_metal", K.STEEL, segments=8, solid=False)
    at = np.arange(BARS, run[-1], BARS)
    m.stamp(_bar(), np.c_[np.interp(at, run, line[:, 0]), np.interp(at, run, line[:, 1]), np.interp(at, run, foot)])


def _name_sign(m: K.Campus, spot, z: float, heading: float, colour, name: str, latin: str, goal: str, letters: str) -> None:
    """A plate on the handrail with the name, an arrow to the left and the university it leads to."""
    out, side = K.outward(heading), K.rightward(heading)
    spot = np.asarray(spot) + out * 0.05
    white, wide = (0.62, 0.62, 0.62), 1.15
    m.box((*spot, z), (wide, 0.012, 0.64), "painted_metal", colour, heading=heading, solid=False)
    face = spot + out * 0.0085
    K.paint(m, name, (*face, z + 0.485), heading, 0.115, white, "ming", width=0.96)
    K.paint(m, latin, (*face, z + 0.385), heading, 0.082, white, "serif")
    K.paint(m, goal, (*face, z + 0.135), heading, 0.105, white, "ming", width=0.96)
    K.paint(m, letters, (*face, z + 0.03), heading, 0.085, white, "serif", width=0.94)
    shape = [(-0.46, 0.0), (-0.32, 0.04), (-0.32, 0.017), (0.46, 0.017), (0.46, -0.017), (-0.32, -0.017), (-0.32, -0.04)]
    corners = np.array([(*(face + side * s), z + 0.315 + t) for s, t in shape])
    m.add(corners, [[0, 6, 1], [2, 5, 4], [2, 4, 3]], "painted_metal", white, solid=False)


def _rule(m: K.Campus, spot, z: float, heading: float, name: str) -> None:
    """A red board, in our own words, that keeps the way for people on foot."""
    K.board(m, *spot, z, heading, 0.62, 0.92, K.RED, [name, "行人步道", "機車止步"], ink=(0.68, 0.68, 0.68), legs=0.75, font="kai", vertical=True, size=0.12)


def _footbridge(m: K.Campus) -> None:
    _, length, _, _ = _bridge()
    line = K.along([_spot(-0.5, 0), _spot(length + 0.5, 0)], 0.6)
    high = np.interp(np.linspace(-0.5, length + 0.5, len(line)), [0, length], [m.at(*BRIDGE[0]) + LIFT, m.at(*BRIDGE[1]) + LIFT])
    K.wall_along(m, line, high - 0.42, high, CLEAR + 2 * KERB, "concrete", K.PATH)
    heading = K.compass(*BRIDGE)  # faces west, where the bridge runs from north to south
    for t in (-1, 1):
        edge = t * (CLEAR + KERB) / 2
        K.wall_along(m, line + (_spot(0, edge) - _spot(0, 0)), high - 0.1, high + KERB_HEIGHT, KERB, "concrete", K.CONCRETE)
    ground = lambda s, t: (m.at(*_spot(s, t)))
    top = (float(high[0]) + KERB_HEIGHT, float(high[-1]) + KERB_HEIGHT)
    west, east = -(CLEAR + KERB) / 2, (CLEAR + KERB) / 2
    # The rails open like a funnel at both ends, as in the photographs.
    for spots in ([(-3.4, -2.6), (-0.5, west), (length + 0.5, west), (length + 1.0, -6.0)], [(-2.4, 2.8), (-0.5, east), (length + 0.5, east), (length + 0.9, 2.9)]):
        feet = [ground(*spots[0]) + 0.1, top[0], top[1], ground(*spots[3]) + 0.1]
        _railing(m, [_spot(*s) for s in spots], feet)
    for s in (length * 0.18, length * 0.82):  # abutments, which reach below the bed of the gully
        K.slab(m, K.rect(*_spot(s, 0), 0.5, CLEAR + 2 * KERB, heading + 90), min(high) - GULLY - 1.2, min(high) - 0.4)
    at = length - 3.4
    level = float(np.interp(at, [0, length], [high[0], high[-1]])) + KERB_HEIGHT
    _name_sign(m, _spot(at, west), level + 0.42, heading + 180, SLATE, "交清小徑", "Chiao-Tsing Path", "交通大學", "NCTU")
    _name_sign(m, _spot(at, east), level + 0.42, heading, K.PURPLE, "清交小徑", "Tsing-Chiao Path", "清華大學", "NTHU")
    _rule(m, _spot(length + 1.15, -3.0), ground(length + 1.15, -3.0), heading - 90, "交清小徑")
    # Bars across the way, set apart so that people pass and motorcycles do not.
    for s, t in ((-1.6, -0.75), (-0.3, 0.72)):
        a, b = _spot(s, t - 0.42), _spot(s, t + 0.42)
        z = m.at(*_spot(s, t)) + LIFT
        K.tube(m, [(*a, z - 0.1), (*a, z + 0.72), (*(a + (b - a) * 0.12), z + 0.8), (*(b - (b - a) * 0.12), z + 0.8), (*b, z + 0.72), (*b, z - 0.1)], 0.025, "painted_metal", K.STEEL)


def _lamps(m: K.Campus, line, template: Mesh, spacing: float, aside: float, first: float = 6.0) -> None:
    """Lamps on the left of a line (aside > 0) or on its right, with the arm over the way."""
    fine = K.along(line, 1.0)
    left = K.sideways(fine)
    for i in range(int(first), len(fine) - 3, int(spacing)):
        x, y = fine[i] + left[i] * aside
        inward = -left[i] * np.sign(aside)
        m.stamp(template, [(x, y, m.at(x, y) - 0.1)], float(np.degrees(np.arctan2(inward[0], inward[1]))))


def build(frame, ground, features) -> Mesh:
    m = K.Campus(frame, ground)
    K.pavement(m, WOOD, PATH_WIDTH, "concrete", K.PATH, LIFT, columns=6)
    _footbridge(m)
    _lamps(m, WOOD, K.lamp_post(), 21, 2.4)
    x, y = 116.6, 28.9  # some 25 m before the bridge, on the right of those who come from 清華
    _rule(m, (x, y), m.at(x, y), 62, "清交小徑")
    kerb = K.along(np.array([(90.6, -95), (91.4, -49.2), (103.3, -37.6)]), 1.5)
    low = m.at(*kerb.T)
    K.wall_along(m, kerb, low - 0.4, low + 0.28, 0.26, "concrete", K.CONCRETE)
    _lamps(m, kerb, K.globe_lamp(3.6), 24, -0.6, 10)
    K.pavement(m, WESTERN, 2.0, "concrete", K.PATH, LIFT)
    _lamps(m, WESTERN, K.lamp_post(), 21, 1.9, 8)
    for t in (-0.55, 0.55):  # steel hoops that keep bicycles out, with room for people between them
        a, b = np.array([5.3 + t - 0.35, -77.6 + t]), np.array([5.3 + t + 0.35, -77.6 + t])
        z = m.at(5.3, -77.6) + LIFT
        K.tube(m, [(*a, z - 0.1), (*a, z + 0.8), (*b, z + 0.8), (*b, z - 0.1)], 0.025, "painted_metal", K.STEEL)
    _rule(m, (7.6, -79.6), m.at(7.6, -79.6), 180, "交清小徑")
    return m


def trees(frame, features) -> list[dict]:
    """Old banyans whose crowns close over the way."""
    turn, m, result = np.random.default_rng(12), K.Campus(frame, lambda x, y: np.zeros(np.shape(x))), []
    built = [m.shape(f).buffer(3.5) for f in features if f["kind"] == "building" and f["shape"] == "area"]
    ways = [K.LineString(m.points(f)).buffer(2.6) for f in features if f["kind"] == "highway" and f["shape"] == "line" and len(f["points"]) > 1]
    taken = [s for s in built + ways if s.distance(K.Point(60, -10)) < 190]
    for line, step, sides in ((WOOD[1:], 10.0, (-1, 1)), (ROAD[1:4], 12.0, (1,)), (WESTERN, 10.0, (-1, 1))):
        fine = K.along(line, 1.0)
        left = K.sideways(fine)
        for side in sides:
            for i in np.arange(turn.uniform(1, step), len(fine) - 2, step).astype(int):
                x, y = fine[i] + left[i] * side * turn.uniform(6.5, 8.5)
                if not any(s.contains(K.Point(x, y)) for s in taken):
                    place = m.scene([x, y])
                    result.append({"species": "banyan", "x": float(place[0]), "y": float(place[1]), "height": float(turn.uniform(9, 13))})
    return result
