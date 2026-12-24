"""Two tall buildings that everybody in the centre of Hsinchu sees: the Ambassador Hotel with the shops beside it, and the bus company's building by the station, once the SOGO store.

The module also fills in storeys and colours of ordinary buildings in the centre that the map leaves open.

The outlines come from the map. The hotel has a published height; every other height is estimated from photos.
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Polygon, box

from ..mesh import Mesh
from . import _hsinchu_parts as H
from ._hsinchu_parts import tone

NAME = "新竹國賓大飯店與客運大樓"
POSITION = (24.80658, 120.97793)
STATION_CORNER = (24.80274, 120.97185)
SOURCES = [
    H.OSM,
    {"source": "Wikipedia: List of tallest buildings in Hsinchu (Ambassador Hotel, 120.4 m, 24 floors)", "license": "facts only", "credit": "Wikipedia contributors", "url": "https://en.wikipedia.org/wiki/List_of_tallest_buildings_in_Hsinchu"},
    {"source": "Photos in Category:Ambassador Hotel (Hsinchu City) and Category:Hsinchu Bus Commercial Building (proportions and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Ambassador_Hotel_(Hsinchu_City)"},
    {"source": "遠見：新竹東門市場（地上三層、地下一層，1977 年重建）", "license": "facts only", "credit": "遠見雜誌", "url": "https://city.gvm.com.tw/article/88445"},
    {"source": "Photos in Category:Hsinchu City Council Hall, Category:Dongmen Market, Category:Hsinchu Forest District Office and Category:Commerce buildings in Hsinchu City (storeys and colours, looked at only)", "license": "facts only", "credit": "Wikimedia Commons", "url": "https://commons.wikimedia.org/wiki/Category:Commerce_buildings_in_Hsinchu_City"},
]
HOTEL, BUS = "新竹國賓大飯店", "新竹客運商業大樓"
TOP = 120.4
BROWN, FIN, LIGHT_GLASS = tone("#8a7567", 0.62), tone("#6d5b50", 0.62), tone("#a9d0c8", 0.6)
WHITE, TEAL = tone("#dadbd8"), tone("#5fb3a6", 0.6)
REACH = 1500.0  # metres around the middle of these houses, so that others of the same name elsewhere stay as they are
KNOWN = {
    "東門市場": {"building:levels": "3", "building:colour": "#c2b8a4"},
    "新竹市議會": {"building:levels": "3", "building:colour": "#dcd8ce"},
    "新竹市議會行政大樓": {"building:levels": "4", "building:colour": "#cdbfa9"},
    "農業部林業及自然保育署新竹分署": {"building:levels": "3", "building:colour": "#7c9f87"},
    "玻璃工藝館 創作工坊": {"building:levels": "2", "building:colour": "#cfcac0"},
    "豐邑承恩東城100": {"building:colour": "#c9b99a"},
    "地球村美日語": {"building:colour": "#8f9da0"},
    "府後停車場": {"location": "underground"},  # lies on layer -1 of the map
}
claim = H.Claim()


def _plan(frame, features) -> tuple[H.Plot, list, H.Plot, dict]:
    """The hotel, the two shop buildings to its left along the street, and the building of the bus company."""
    here = frame.to_local(*POSITION)
    hotel = H.plot(H.named(features, HOTEL, near=here)["points"], 147.0)
    at = hotel.placed(Mesh(), 0.0)
    shops = []
    for f in features:
        if f["kind"] == "building" and f["shape"] == "area" and f["type"] == "apartments" and np.hypot(*(np.mean(f["points"], 0) - (hotel.x, hotel.y))) < 110:
            shape = Polygon(at.local(*np.asarray(f["points"], float).T))
            x, y = shape.centroid.coords[0]
            if -hotel.width / 2 - 70 < x < -hotel.width / 2 and 0 < y < hotel.depth:
                shops.append((x, f, shape))
    shops.sort(key=lambda s: -s[0])
    bus = H.named(features, BUS, near=frame.to_local(*STATION_CORNER))
    return hotel, shops[:2], H.plot(bus["points"], 285.0), bus


def amend(features) -> None:
    """Only gaps are filled: what the map says stays."""
    houses = [f for f in features if f["kind"] == "building" and f["shape"] == "area" and f["tags"].get("name") in KNOWN]
    if not houses:
        return
    centre = np.median([np.mean(f["points"], 0) for f in houses], 0)
    for f in houses:
        if np.hypot(*(np.mean(f["points"], 0) - centre)) < REACH:
            for key, value in KNOWN[f["tags"]["name"]].items():
                f["tags"].setdefault(key, value)


def site(frame, ground, features) -> list[dict]:
    hotel, shops, _, bus = _plan(frame, features)
    claim.set(hotel.ring(0.3), *(Polygon(f["points"]).buffer(0.3) for _, f, _ in shops), Polygon(bus["points"]).buffer(0.3))
    return [H.level(ground, hotel.ring(1.0), 6.0), H.level(ground, bus["points"], 4.0)]


replaces = claim.holds


def _fins(m: H.Placed, xs, low: float, high: float, out: float = 0.5, wide: float = 0.7) -> None:
    H.blocks(m, [(x - wide / 2, x + wide / 2, -out, 0.02, low, high) for x in xs], "stone", FIN, bottom=True)


def _hotel(m: H.Placed, w: float, d: float) -> None:
    """Blank walls with fins below, a band of pale glass, then fourteen floors of rooms under flaring cornices."""
    shoulder, middle, low, high, step = 112.0, 0.27 * w, 46.0, 57.0, 3.7
    H.block(m, -w / 2, w / 2, 0.0, d, -1.5, shoulder, "stone", BROWN)
    H.block(m, -middle, middle, -0.9, d + 0.9, 10.0, TOP - 1.2, "stone", BROWN, bottom=True)
    H.block(m, -w / 2 - 0.9, w / 2 + 0.9, d * 0.27, d * 0.73, 10.0, TOP - 1.2, "stone", BROWN, bottom=True)
    for a, b, c, e, top in ((-w / 2, w / 2, 0.0, d, shoulder), (-middle, middle, -0.9, d + 0.9, TOP - 1.2), (-w / 2 - 0.9, w / 2 + 0.9, d * 0.27, d * 0.73, TOP - 1.2)):
        H.blocks(m, [(a - 0.8, b + 0.8, c - 0.8, e + 0.8, top - 1.5, top - 0.3), (a - 1.6, b + 1.6, c - 1.6, e + 1.6, top - 0.3, top + 1.2)], "stone", FIN, bottom=True)
    # Four faces: (axes, width, half width of the part that stands out)
    faces = [(m.side(-w / 2, 0.0, 0.0), w, middle), (m.side(w / 2, d, 180.0), w, middle), (m.side(w / 2, 0.0, 270.0), d, d * 0.23), (m.side(-w / 2, d, 90.0), d, d * 0.23)]
    for k, (f, wide, half) in enumerate(faces):
        c, out = wide / 2, -0.9
        front = H.Placed(f, 0.0, out, 0.0, 180.0)
        bays = np.linspace(c - half + 1.6, c + half - 1.6, 7 if wide > 50 else 5)
        _fins(front, bays, 10.0, low)
        floors = np.arange(high + 1.0, shoulder - 4.0, step)
        pitch = bays[1] - bays[0]
        middles = (bays[1:] + bays[:-1]) / 2
        H.blocks(front, [(x - pitch * 0.40, x + pitch * 0.40, -0.25, 0.02, low, high) for x in middles], "glass", LIGHT_GLASS, bottom=True)
        H.blocks(front, [(x - pitch * 0.42, x + pitch * 0.42, -0.30, 0.02, low + j * 2.2, low + j * 2.2 + 0.16) for x in middles for j in range(6)], "painted_metal", FIN, bottom=True, solid=False)
        H.block(front, bays[0] - 0.4, bays[-1] + 0.4, -0.05, 0.02, high + 0.4, shoulder + 1.0, "glass", (0.03, 0.03, 0.032), bottom=True)
        _fins(front, bays, high, TOP - 2.6, 0.55, 0.6)
        H.blocks(front, [(x - pitch * 0.32, x + pitch * 0.32, -0.75, 0.0, z, z + 1.1) for x in middles for z in floors], "stone", tone("#9b8672", 0.62), bottom=True)
        for side in (-1, 1):
            edge = c + side * (half + (wide / 2 - half) / 2)
            xs = edge + np.linspace(-1, 1, 4 if wide > 50 else 3) * (wide / 2 - half) * 0.32
            H.blocks(f, [(x - 0.55, x + 0.55, -0.03, 0.02, z + 0.9, z + 2.4) for x in xs for z in np.r_[floors[0] - 2 * step, floors[0] - step, floors]], "glass", H.PANE, bottom=True, solid=False)
        if k == 0:  # entrance: a tall glass front under a canopy
            H.block(front, c - 11.5, c + 11.5, -0.12, 0.92, 0.0, 9.4, "glass", H.PANE)
            H.blocks(front, [(x - 0.12, x + 0.12, -0.2, 0.0, 0.0, 9.4) for x in np.linspace(c - 11.5, c + 11.5, 11)], "painted_metal", tone("#4a4440"))
            H.blocks(front, [(c - 12.0, c + 12.0, -0.25, 0.0, z, z + 0.25) for z in (3.4, 6.4)] + [(c - 8.0, c + 8.0, -5.0, 0.0, 4.3, 4.8)], "painted_metal", tone("#4a4440"), bottom=True)
            H.blocks(front, [(c + s * 13.6 - 1.7, c + s * 13.6 + 1.7, -1.2, 0.92, 0.0, 10.4) for s in (-1, 1)], "stone", FIN)
            H.sign(front, "國賓大飯店", c + 13.6, -1.2, 7.4, 0.56, tone("#c9bda0"), "ming")
        else:
            H.block(f, 0.0, wide, -0.06, 0.02, 0.0, 9.8, "stone", FIN)


def _shop(m: H.Placed, shape, height: float) -> None:
    """A windowless store: fins, tall dark slots of glass and a crown of level louvres."""
    H.slab(m, shape, -4.0, height - 5.0, "stone", BROWN)  # the land falls by more than two metres to the back
    H.slab(m, shape.buffer(0.4, join_style="mitre"), height - 5.0, height, "stone", FIN, top="concrete", top_colour=H.CONCRETE)
    for z in np.arange(height - 4.6, height - 0.3, 0.9):
        H.slab(m, shape.buffer(0.65, join_style="mitre"), z, z + 0.35, "painted_metal", tone("#8b7a6c", 0.7))
    x0, y0, x1, _ = shape.bounds
    f = m.side(x0, y0 - 0.05, 0.0)
    wide = x1 - x0
    xs = np.linspace(wide * 0.16, wide * 0.84, max(4, round(wide / 5.5)))
    pitch = xs[1] - xs[0]
    H.blocks(f, [(x + pitch * 0.18, x + pitch * 0.82, -0.05, 0.03, 9.0, height - 8.0) for x in xs[:-1]], "glass", H.PANE, bottom=True)
    _fins(f, xs, 6.0, height - 7.5, 0.6, 0.8)
    H.block(f, wide * 0.08, wide * 0.92, -0.08, 0.05, -1.5, 5.4, "glass", H.PANE)
    H.block(f, wide * 0.05, wide * 0.95, -2.4, 0.0, 5.4, 6.0, "painted_metal", tone("#4a4440"), bottom=True)


def _bus_company(m: H.Placed, shape, w: float) -> None:
    """White panels with strips of green glass; the end at the station is higher and carries an empty billboard."""
    split, high, low = w * 0.10, 46.0, 37.0
    x0, y0, x1, y1 = shape.bounds
    tall, rest = shape.intersection(box(split, y0 - 1, x1 + 1, y1 + 1)), shape.intersection(box(x0 - 1, y0 - 1, split, y1 + 1))
    H.slab(m, shape.buffer(-1.2, join_style="mitre"), -1.5, 7.0, "glass", H.PANE)
    ring = np.array(shape.buffer(-0.5, join_style="mitre").exterior.segmentize(8.0).coords)[:-1, :2]
    H.blocks(m, [(x - 0.45, x + 0.45, y - 0.45, y + 0.45, -1.0, 4.6) for x, y in ring], "stone", tone("#4b3430"))
    H.slab(m, shape, 4.4, 5.6, "painted_metal", WHITE, bottom=True)
    H.slab(m, shape, 7.0, low - 14.0, "painted_metal", WHITE, bottom=True)
    H.slab(m, tall, low - 14.0, high, "painted_metal", WHITE, top="concrete", top_colour=H.CONCRETE)
    # Open decks in the upper floors of the lower end
    H.slab(m, rest.buffer(-1.6, join_style="mitre"), low - 14.0, low - 0.5, "glass", H.PANE)
    for z in np.arange(low - 14.0, low, 3.5):
        H.slab(m, rest, z - 0.2, z + 1.1, "painted_metal", WHITE, bottom=True)
    H.slab(m, rest, low - 0.4, low, "painted_metal", WHITE, top="concrete", top_colour=H.CONCRETE, bottom=True)
    for part, z, tallness in ((tall, high, 5.0), (rest.intersection(box(x0, y0 - 1, x0 + 16, y0 + 16)), low, 4.0)):
        H.slab(m, part.buffer(-1.0, join_style="mitre"), z, z + tallness, "painted_metal", tone("#b9b4a6"))
    # Seams and glass strips on the long face to the street and on the face to the station
    f = m.side(split, y0 - 0.03, 0.0)
    wide = x1 - split
    strips = [(wide * 0.05, wide * 0.42, high - 5.6), *((wide * 0.46, wide * 0.92, z) for z in (high - 3.4, high - 6.6, high - 9.6, high - 12.6))]
    H.blocks(f, [(a, b, -0.02, 0.05, z, z + 1.3) for a, b, z in strips], "glass", TEAL, bottom=True, solid=False)
    H.blocks(f, [(x, x + 0.9, -0.02, 0.05, z, z + 1.1) for x, z in ((2.0, high - 11), (2.0, high - 15), (2.0, high - 19), (wide * 0.9, high - 17), (wide * 0.9, high - 21), (wide * 0.9, high - 25))], "glass", TEAL, bottom=True, solid=False)
    for g, length in ((m.side(x0, y0 - 0.02, 0.0), x1 - x0),):
        H.blocks(g, [(0.0, length, -0.01, 0.03, z, z + 0.05) for z in np.arange(8.5, low - 14.5, 1.75)], "painted_metal", tone("#a9aaa7"), bottom=True, solid=False)
    H.sign(f, BUS, wide * 0.42, -0.02, high - 3.6, 1.7, tone("#8a5a34"), "hei", depth=0.15)
    line = np.array(shape.exterior.coords)[:, :2]
    a, b = max(zip(line, line[1:]), key=lambda s: np.hypot(*(s[1] - s[0])) * (min(s[0][0], s[1][0]) > split and abs(s[1][1] - s[0][1]) > 20))
    if a[1] > b[1]:
        a, b = b, a
    turn = float(np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))
    g, length = m.side(a[0], a[1], (360.0 - turn) % 360), float(np.hypot(*(b - a)))
    H.blocks(g, [(length * 0.08, length * 0.92, -0.05, 0.05, high - 5.6, high - 3.4)], "glass", TEAL, bottom=True, solid=False)
    H.blocks(g, [(length * 0.42 + k * 2.2, length * 0.42 + k * 2.2 + 0.5, -0.35, 0.05, 11.0, high - 7.5) for k in range(4)], "painted_metal", tone("#6d706c"), bottom=True)
    H.blocks(g, [(length * 0.74, length * 0.74 + 1.4, -0.05, 0.05, z, z + 1.4) for z in np.arange(9.0, high - 7.0, 3.5)], "glass", H.PANE, bottom=True, solid=False)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    hotel, shops, bus, outline = _plan(frame, features)
    m = hotel.placed(mesh, H.levels(ground, hotel.ring(0.5))[0] + 0.05)
    _hotel(m, hotel.width, hotel.depth)
    for (_, _, shape), height in zip(shops, (58.0, 40.0)):
        _shop(m, shape, height)
    m = bus.placed(mesh, H.levels(ground, outline["points"])[0] + 0.05)
    _bus_company(m, Polygon(m.local(*np.asarray(outline["points"], float).T)), bus.width / 2)
    return mesh
