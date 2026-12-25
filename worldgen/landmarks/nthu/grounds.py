"""Sports grounds: running track with its stands, baseball, basketball, volleyball and tennis courts, and the outdoor stairs.

Outlines were read from the aerial photograph of 2024. Courts have their official sizes; heights are estimated.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import LineString, Point, Polygon

from ...compose.walks import stepped
from . import kit as K

TARTAN, COURT_RED, COURT_GREEN, COURT_BLUE = (0.215, 0.052, 0.042), (0.165, 0.028, 0.028), (0.040, 0.112, 0.050), (0.018, 0.036, 0.098)
TENNIS_GREEN, CLAY, LINE = (0.042, 0.084, 0.048), (0.26, 0.072, 0.036), (0.62, 0.62, 0.60)
OVAL, INNER, OUTER = LineString([(-449.8, 368.8), (-449.8, 449.2)]), 36.2, 46.4
SPRINT = Polygon([(-413, 331), (-403.6, 331), (-403.6, 486), (-413, 486)])
BASKET, BASKET_TURN = [(-324.0, 627.4), (-322.2, 608.0), (-320.6, 588.6), (-319.0, 569.8)], 5.0
BASKET_FLOOR = [(-341.8, 633.6), (-306.5, 637.5), (-301.8, 557.0), (-336.0, 554.0)]
TENNIS, TENNIS_TURN = [(-487.8, 630.1), (-473.1, 633.2), (-458.5, 636.8), (-443.9, 640.0)], 12.6
TENNIS_FLOOR = [(-499.5, 648.0), (-440.0, 660.5), (-435.0, 630.0), (-446.0, 621.0), (-494.0, 612.5)]
VOLLEY, VOLLEY_FLOOR = [(-363.9, 350.0), (-363.9, 365.0), (-363.9, 380.0)], (-378.5, 339.0, -350.7, 390.8)
STANDS = [(-388.0, 430.0, 489.0), (-385.2, 333.0, 387.0)]  # x of the middle, first and last y
TRIBUNE = (-387.0, 408.0, 24.0, 10.0)
ADDED = "worldgen:added"

# After the aerial photograph of 2024: a place on a road that the map draws without its width, how wide it is, at which edge cars stand (seen in the
# direction in which it is drawn), and the corner from which on, where it is a part of a longer line.
ROADS = [((70.0, 545.0), 7.5, "right", None), ((118.0, 608.5), 7.5, "right", (84.8, 564.5)), ((150.0, 604.7), 7.5, "left", None)]
# The strip before 桌球館 with its bays, and the free place before the door between them.
APRON, BAYS = (-327.0, 404.8, -314.4, 429.0), [(-324.4, 406.6, -319.1, 416.7), (-324.4, 422.4, -319.1, 427.5)]


def ways(features: list[dict], shift) -> None:
    """Roads with parked cars and a small parking place, which the map lacks."""
    features[:] = [f for f in features if f["tags"].get(ADDED) != "ways"]  # amend() may run again
    for spot, width, side, corner in ROADS:
        lines = [f for f in features if f["kind"] == "highway" and f["shape"] == "line" and f["type"] == "service" and len(f["points"]) > 1]
        road = min(lines, key=lambda f: LineString(np.asarray(f["points"], float)[:, :2]).distance(Point(np.add(spot, shift))), default=None)
        if road is None or LineString(np.asarray(road["points"], float)[:, :2]).distance(Point(np.add(spot, shift))) > 3.0:
            continue
        points = road["points"]
        cut = 0 if corner is None else int(np.hypot(*(np.asarray(points, float)[:, :2] - np.add(corner, shift)).T).argmin())
        if cut:  # the piece behind the corner becomes a road of its own
            road["points"] = points[:cut + 1]
            road = {**road, "points": points[cut:], "tags": dict(road["tags"])}
            features.append(road)
        road["tags"].update({"width": str(width), "surface": "asphalt", f"parking:{side}": "lane"})
    for kind, type_, (x0, y0, x1, y1) in [("highway", "service", APRON), *(("amenity", "parking", bay) for bay in BAYS)]:
        ring = (np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]) + shift).tolist()
        features.append({"kind": kind, "type": type_, "shape": "area", "points": ring, "holes": [], "tags": {"area": "yes", "surface": "asphalt", ADDED: "ways"}})


def _volley_floor() -> Polygon:
    x0, y0, x1, y1 = VOLLEY_FLOOR
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).buffer(-5).buffer(5)


def _track() -> Polygon:
    return OVAL.buffer(OUTER, quad_segs=24).union(SPRINT)


def _ends() -> Polygon:
    """The red half circles inside the oval, north and south of the lawn."""
    return OVAL.buffer(INNER, quad_segs=24).difference(Polygon([(-500, 357.5), (-400, 357.5), (-400, 459.5), (-500, 459.5)]))


def floors(add) -> None:
    add(_track().difference(OVAL.buffer(INNER, quad_segs=24)))
    add(_ends())
    for ring in (BASKET_FLOOR, TENNIS_FLOOR):
        add(Polygon(ring))
    add(_volley_floor())
    add(Polygon([(-403.0, 392.0), (-382.0, 392.0), (-382.0, 424.0), (-403.0, 424.0)]))


def sites(m: K.Campus) -> list[dict]:
    """Every ground is level."""
    result = []
    for shape, fade in ((_track().buffer(2), 5.0), (Polygon(BASKET_FLOOR).buffer(0.8), 4.0), (Polygon(TENNIS_FLOOR).buffer(0.8), 4.0), (_volley_floor().buffer(0.8), 4.0)):
        ring = np.asarray(shape.simplify(0.3).exterior.coords)
        inside = np.vstack([ring * t + np.array(shape.centroid.coords[0]) * (1 - t) for t in (0.2, 0.5, 0.8)])
        result.append({"ring": m.scene(ring).tolist(), "height": float(np.median(m.at(*inside.T))), "fade": fade})
    return result


class Court:
    """Lines and floors on level ground, in metres along (t) and across (s) a court."""

    def __init__(self, m: K.Campus, x: float, y: float, turn: float, z: float):
        a = np.radians(turn)
        self.m, self.c, self.z, self.turn = m, np.array([x, y]), z, turn
        self.u, self.v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])

    def at(self, s, t) -> np.ndarray:
        return self.c + np.multiply.outer(np.asarray(s, float), self.u) + np.multiply.outer(np.asarray(t, float), self.v)

    def floor(self, w: float, d: float, colour, lift: float = 0.012, surface: str = "concrete", s: float = 0.0, t: float = 0.0) -> None:
        K.lid(self.m, np.array([self.at(s - w / 2, t - d / 2), self.at(s + w / 2, t - d / 2), self.at(s + w / 2, t + d / 2), self.at(s - w / 2, t + d / 2)]), self.z + lift, surface, colour)

    def line(self, points, width: float = 0.06) -> None:
        points = np.asarray(points, float)
        K.ribbon(self.m, self.at(points[:, 0], points[:, 1]), self.z + 0.026, width / 2, -width / 2, "plaster", LINE, solid=False)

    def box(self, s0: float, t0: float, s1: float, t1: float, width: float = 0.06) -> None:
        self.line([(s0, t0), (s1, t0), (s1, t1), (s0, t1), (s0, t0)], width)

    def round(self, s: float, t: float, r: float, a0: float, a1: float) -> None:
        a = np.radians(np.linspace(a0, a1, 20))
        self.line(np.c_[s + r * np.cos(a), t + r * np.sin(a)])

    def net(self, half: float, low: float, high: float) -> None:
        """A net across the court, along t, on two posts."""
        for t in (-half, half):
            self.m.box((*self.at(0, t), self.z - 0.2), (0.09, 0.09, high + 0.3), "painted_metal", K.STEEL, heading=-self.turn, solid=False)
        a, b = self.at(0, -half), self.at(0, half)
        net(self.m, a, b, self.z + low, self.z + low, high - low, K.DARK, upright=True)
        self.m.beam((*a, self.z + high), (*b, self.z + high), 0.03, 0.07, "plaster", LINE, solid=False)


def net(m, a, b, za: float, zb: float, high: float, colour, upright: bool = False) -> None:
    """A sheet of threads from a to b, standing on the heights za and zb. upright: they run up and along, not slanting."""
    long = float(np.hypot(*(np.asarray(b) - a)))
    uv = np.array([(0, 0), (long, 0), (long, high), (0, high)])
    if upright:
        uv = uv @ np.array([(0.7071, -0.7071), (0.7071, 0.7071)])
    m.quad((*a, za), (*b, zb), (*b, zb + high), (*a, za + high), "wire", colour, uv=uv, solid=False)


def _level(m: K.Campus, shape: Polygon) -> float:
    return float(np.median(m.at(*np.asarray(shape.buffer(-2).exterior.segmentize(3).coords)[:, :2].T)))


def _goal(m: K.Campus, x: float, y: float, z: float, heading: float, width: float = 7.32, high: float = 2.44, deep: float = 1.6) -> None:
    out, side = K.outward(heading), K.rightward(heading)
    a, b = np.array([x, y]) - side * width / 2, np.array([x, y]) + side * width / 2
    back = -out * deep
    K.tube(m, [(*a, z), (*a, z + high)], 0.06, "painted_metal", K.WHITE, solid=True)
    K.tube(m, [(*b, z), (*b, z + high)], 0.06, "painted_metal", K.WHITE, solid=True)
    K.tube(m, [(*a, z + high), (*b, z + high)], 0.06, "painted_metal", K.WHITE)
    for p in (a, b):
        K.tube(m, [(*p, z + high), (*(p + back), z + 0.04), (*p, z + 0.04)], 0.03, "painted_metal", K.STEEL, sides=4)
    K.tube(m, [(*(a + back), z + 0.04), (*(b + back), z + 0.04)], 0.03, "painted_metal", K.STEEL, sides=4)


def track(m: K.Campus) -> None:
    oval, inner = _track(), OVAL.buffer(INNER, quad_segs=24)
    z = _level(m, oval)
    K.carpet(m, oval.difference(inner), 0.05, "concrete", TARTAN, cell=8.0)
    K.carpet(m, _ends(), 0.05, "concrete", TARTAN, cell=8.0)
    K.wall_along(m, K.along(np.asarray(inner.exterior.coords), 4.0), z - 0.1, z + 0.09, 0.08, "concrete", K.WHITE, solid=False)
    for k in range(1, 9):
        ring = np.asarray(OVAL.buffer(INNER + 0.1 + 1.22 * k, quad_segs=24).exterior.coords)
        K.ribbon(m, K.along(ring, 5.0), z + 0.07, 0.03, -0.03, "plaster", LINE, solid=False)
    for x in (-406.8, -405.6, -404.4):
        K.ribbon(m, np.array([(x, 332.0), (x, 485.0)]), z + 0.07, 0.03, -0.03, "plaster", LINE, solid=False)
    for y in (344.0, 444.0):  # start and finish of the 100 metres
        K.ribbon(m, np.array([(-413.4, y), (-404.4, y)]), z + 0.07, 0.04, -0.04, "plaster", LINE, solid=False)
    for x, y, heading in ((-464.5, 456.8, 180), (-461.0, 359.5, 0), (-483.5, 431.0, 90), (-417.0, 434.0, 270), (-482.0, 383.0, 90), (-415.8, 383.0, 270)):
        _goal(m, x, y, z, heading)
    K.carpet(m, Polygon([(-506, 363), (-503, 363), (-503, 446), (-506, 446)]), 0.05, "concrete", TARTAN)  # run-up of the long jump


def stands(m: K.Campus) -> None:
    """White rows of seats that look west over the track, and between them the tribune with its roof."""
    pale = (0.56, 0.555, 0.53)
    for x, y0, y1 in STANDS:
        z = float(m.at(np.full(9, x), np.linspace(y0, y1, 9)).max()) + 0.05
        for k in range(6):
            K.slab(m, K.rect(x - 2.6 + 1.0 * k, (y0 + y1) / 2, 1.02, y1 - y0), z - 1.5, z + 0.40 * (k + 1), "concrete", pale)
        K.slab(m, K.rect(x + 3.3, (y0 + y1) / 2, 0.2, y1 - y0), z - 1.5, z + 3.5, "concrete", pale)
    x, y, long, deep = TRIBUNE
    z = float(m.at(*K.rect(x, y, deep, long).T).max())
    floor = z + 1.2
    K.slab(m, K.rect(x, y, deep, long), z - 1.5, floor, "concrete", pale)
    K.slab(m, K.rect(x + deep / 2 - 0.15, y, 0.3, long), floor, floor + 4.2, "plaster", K.WHITE)
    for k in range(4):
        K.slab(m, K.rect(x + 0.2 + 1.0 * k, y, 1.0, long - 1.0), floor, floor + 0.38 * (k + 1), "concrete", pale)
    for py in np.linspace(y - long / 2 + 0.4, y + long / 2 - 0.4, 4):
        for px in (x - 2.6, x + deep / 2 - 0.5):
            K.slab(m, K.rect(px, py, 0.4, 0.4), floor, floor + 4.2, "plaster", K.WHITE)
    K.slab(m, K.rect(x + 0.2, y, deep + 0.8, long + 0.8), floor + 4.2, floor + 4.6, "concrete", K.WHITE)
    K.paint(m, "司令台", (x - deep / 2 - 0.21, y, floor + 4.24), 270, 0.3, K.PURPLE, "kai")
    for py in (y - 7.5, y + 7.5):
        K.stairs(m, x - deep / 2, py, 270, 2.4, floor, landing=0.4)
    m.box((x - deep / 2 + 1.0, y, floor), (1.0, 0.6, 1.1), "wood", K.TIMBER, heading=90)


def _hoop(court: Court, sign: int) -> None:
    m, z, heading = court.m, court.z, (270 if sign > 0 else 90) - court.turn
    post = court.at(sign * 15.2, 0)
    out = K.outward(heading)
    m.box((*post, z - 0.3), (0.22, 0.22, 3.2), "painted_metal", (0.05, 0.10, 0.25), heading=heading)
    m.beam((*post, z + 2.8), (*(post + out * 2.1), z + 3.2), 0.14, 0.14, "painted_metal", (0.05, 0.10, 0.25), solid=False)
    c = post + out * 2.15
    m.box((*c, z + 2.9), (1.8, 0.05, 1.05), "plaster", K.WHITE, heading=heading)
    m.box((*(c + out * 0.03), z + 3.02), (0.62, 0.012, 0.47), "painted_metal", K.RED, heading=heading, solid=False)
    m.box((*(c + out * 0.037), z + 3.07), (0.52, 0.012, 0.37), "plaster", K.WHITE, heading=heading, solid=False)
    a, q = np.linspace(0, 2 * np.pi, 17), c + out * 0.40
    K.tube(m, np.c_[q[0] + 0.225 * np.cos(a), q[1] + 0.225 * np.sin(a), np.full(17, z + 3.05)], 0.012, "painted_metal", (0.55, 0.12, 0.02), sides=4)
    m.lathe((*q, z + 2.62), [(0.14, 0), (0.16, 0.16), (0.225, 0.42)], "wire", (0.55, 0.55, 0.52), segments=8, solid=False)


def play_basketball(court: Court, colour, key) -> None:
    """Coat, lines and hoops of one court, 28 by 15 metres."""
    court.floor(29.0, 15.6, colour)
    court.box(-14, -7.5, 14, 7.5)
    court.line([(0, -7.5), (0, 7.5)])
    court.round(0, 0, 1.8, 0, 360)
    for s in (-1, 1):
        court.floor(5.8, 4.9, key, 0.018, s=s * 11.1)
        court.box(s * 14, -2.45, s * 8.2, 2.45)
        court.round(s * 8.2, 0, 1.8, 90 if s > 0 else -90, 270 if s > 0 else 90)
        court.round(s * 12.4, 0, 6.75, 102 if s > 0 else -78, 258 if s > 0 else 78)
        _hoop(court, s)


def basketball(m: K.Campus) -> None:
    shape = Polygon(BASKET_FLOOR)
    z = _level(m, shape) + 0.05
    K.lid(m, shape, z, "concrete", COURT_RED)
    for x, y in BASKET:
        play_basketball(Court(m, x, y, BASKET_TURN, z), COURT_GREEN, (0.24, 0.165, 0.16))


def play_tennis(court: Court, colour) -> None:
    court.floor(23.8, 11.0, colour)
    court.box(-11.885, -5.485, 11.885, 5.485, 0.08)
    for t in (-4.115, 4.115):
        court.line([(-11.885, t), (11.885, t)])
    for s in (-6.4, 6.4):
        court.line([(s, -4.115), (s, 4.115)])
    court.line([(-6.4, 0), (6.4, 0)])
    court.net(6.4, 0.08, 1.0)


def tennis(m: K.Campus) -> None:
    shape = Polygon(TENNIS_FLOOR)
    z = _level(m, shape) + 0.05
    K.lid(m, shape, z, "concrete", TENNIS_GREEN)
    for x, y in TENNIS:
        play_tennis(Court(m, x, y, TENNIS_TURN + 90, z), COURT_BLUE)
    fence(m, shape.buffer(0.3, join_style="mitre"), 3.6, gap=(-447.5, 620.5))


def volleyball(m: K.Campus) -> None:
    shape = _volley_floor()
    z = _level(m, shape) + 0.05
    K.lid(m, shape, z, "concrete", (0.032, 0.118, 0.060))
    for x, y in VOLLEY:
        court = Court(m, x, y, 0.0, z)
        court.box(-9, -4.5, 9, 4.5)
        for s in (-3, 0, 3):
            court.line([(s, -4.5), (s, 4.5)])
        court.net(5.0, 1.35, 2.35)


def fence(m: K.Campus, shape: Polygon, high: float, gap=None, colour=(0.035, 0.10, 0.06), at=None) -> None:
    """A wire fence on posts. The part near gap is left open. at: height of the ground, if m does not know it."""
    ring = np.asarray(shape.simplify(0.1).exterior.coords)[:, :2]
    fence_along(m, np.concatenate([K.along(ring[k:k + 2], 3.0)[:-1] for k in range(len(ring) - 1)] + [ring[-1:]]), at or m.at, high, gap, colour)  # with a post at every corner


def fence_along(m, line: np.ndarray, at, high: float, gap=None, colour=(0.035, 0.10, 0.06)) -> None:
    """The same along a line, with a post at every point."""
    z = np.asarray(at(*line.T), float)
    for k in range(len(line) - 1):
        a, b = line[k], line[k + 1]
        if gap and np.hypot(*((a + b) / 2 - gap)) < 2.6:
            continue
        m.box((*a, z[k] - 0.4), (0.07, 0.07, high + 0.4), "painted_metal", colour, solid=False)
        for h in (0.1, high / 2, high):
            m.beam((*a, z[k] + h), (*b, z[k + 1] + h), 0.04, 0.04, "painted_metal", colour, solid=h < high)
        net(m, a, b, z[k] + 0.1, z[k + 1] + 0.1, high - 0.1, colour)
        m.quad((*a, z[k] - 0.3), (*b, z[k + 1] - 0.3), (*b, z[k + 1] - 0.05), (*a, z[k] - 0.05), "concrete", K.CONCRETE)


def baseball(m: K.Campus) -> None:
    """The red infield with its bases, the mound and the net behind the home plate."""
    home, u = np.array([-360.5, 614.5]), np.array([-np.sqrt(0.5), -np.sqrt(0.5)])
    skin = Point(-386.0, 588.5).buffer(22.0).union(Polygon([(-404, 606), (-398, 624), (-356, 624), (-353, 617), (-364.5, 584)])).buffer(-2).buffer(2)
    K.carpet(m, skin, 0.045, "concrete", CLAY)
    v = np.array([-u[1], u[0]])
    ahead = 27.43 / np.sqrt(2)
    bases = [home, home + u * ahead + v * ahead, home + u * 2 * ahead, home + u * ahead - v * ahead]
    for p in bases:
        m.box((*p, m.at(*p) + 0.03), (0.42, 0.42, 0.09), "plaster", K.WHITE, heading=45, solid=False)
    for p in (bases[1], bases[3]):
        K.ribbon(m, K.along([home, p + (p - home) * 0.35], 2.0), m.at(*K.along([home, p + (p - home) * 0.35], 2.0).T) + 0.06, 0.05, -0.05, "plaster", LINE, solid=False)
    mound = home + u * 18.44
    m.lathe((*mound, m.at(*mound) - 0.1), [(2.7, 0.1), (1.0, 0.33), (0.0, 0.35)], "concrete", CLAY, segments=24)
    a = np.radians(np.linspace(-10, 100, 12))
    line = home + np.c_[np.cos(a), np.sin(a)] * 7.5
    z = m.at(*line.T)
    K.posts(m, line, z, 2.6, 0.12, 7.0, "painted_metal", (0.10, 0.20, 0.14), sink=0.5, solid=True)
    for k in range(len(line) - 1):
        net(m, line[k], line[k + 1], z[k], z[k + 1], 7.0, (0.10, 0.20, 0.14))
    for h in (2.4, 4.7, 7.0):
        K.tube(m, np.c_[line, z + h], 0.02, "painted_metal", (0.10, 0.20, 0.14), sides=4)


def flights(m: K.Campus, features: list[dict], campus: Polygon) -> None:
    """Handrails of the many outdoor stairs of the campus, such as those of the dormitories. They stand on the low walls that compose/walks.py lays beside its steps."""
    for f in features:
        if f["type"] != "steps" or f["shape"] != "line" or f["tags"].get("bridge") not in (None, "no") or len(f["points"]) < 2:
            continue
        if not campus.contains(Point(np.mean([p[:2] for p in f["points"]], axis=0))):
            continue
        line = K.along(m.points(f), 0.1)
        z = m.at(*line.T)
        if len(line) <= 60 or not stepped(abs(z[-1] - z[0]), len(line) * 0.1):
            continue
        rail = (line + K.sideways(line) * (min(float(f["tags"].get("width", 2.2)), 6.0) / 2 + 0.1))[::8]
        K.tube(m, np.c_[rail, z[::8] + 1.1], 0.028, "painted_metal", K.STEEL)
        K.posts(m, rail, z[::8], 2.2, 0.05, 1.1, "painted_metal", K.STEEL, sink=0.4)


def build(m: K.Campus, features: list[dict], campus: Polygon) -> None:
    flights(m, features, campus)
    for make in (track, stands, basketball, tennis, volleyball, baseball):
        make(m)
