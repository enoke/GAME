"""Furniture and layouts specific to the Guangfu campus. Pieces face +y, as in pieces.py."""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point, box

from .fabric import _cut
from .pieces import ANY, BLUE, DARK, GREY, OAK, RED, SCREEN, STEEL, WHITE, YELLOW, blackboard, computer, food_counter, piece
from .programme import ROOMS as STANDARD

TEAL = (0.035, 0.23, 0.22)
INK = (0.025, 0.055, 0.075)
RUST = (0.37, 0.075, 0.035)

ROOMS = {
    "circuits": dict(STANDARD["lab"], name="電子電路實驗室", floor="epoxy"),
    "code_lab": dict(STANDARD["computer"], name="電腦實習室"),
    "wafer_lab": dict(STANDARD["cleanlab"], name="無塵室", width=(7.6, 11.8, 16.0), deep=6.0, door="double"),
    "chalk_hall": dict(STANDARD["lecture"], name="階梯教室", width=(10.0, 14.4, 19.0), deep=7.2, floor="wood"),
    "concert": dict(STANDARD["theatre"], name="中正堂觀眾席"),
    "studio_stage": dict(STANDARD["theatre"], name="演藝廳"),
    "commons_dorm": dict(STANDARD["lounge"], name="宿舍交誼廳"),
    "dorm_food": dict(STANDARD["canteen"], name="女二餐", door="double"),
    "food_hall": dict(STANDARD["canteen"], name="學生餐廳"),
    "club_hall": dict(STANDARD["lounge"], name="社團廣場"),
    "games": dict(STANDARD["court"], name="綜合球場"),
    "practice": dict(STANDARD["badminton"], name="綜合練習場"),
}


def _letters(p, text, x, y, z, height, colour, font="hei"):
    """One flat face per stroke, shared by all copies of a sign."""
    from ..lettering import outlines
    parts, width = outlines(text, font)
    for shape in parts:
        points = _cut(shape.simplify(0.009))
        if len(points):
            p.add(np.c_[x + (width / 2 - points[:, 0]) * height, np.full(len(points), y), z + height * points[:, 1]],
                  np.arange(len(points)).reshape(-1, 3), colour, "paint")


def _lead(p, points, colour, r=0.005):
    for a, b in zip(points, points[1:]):
        p.tube(a, b, r, colour, "rubber", sides=4)


@piece(3.6, 0.14)
def chalk_plot(p):
    blackboard(p)
    chalk = (0.64, 0.68, 0.57)
    _letters(p, "V = IR", 1.02, -0.014, 1.72, 0.21, chalk, "serif")
    _letters(p, "v(t) = A sin(2πft)", 0.97, -0.014, 1.33, 0.15, chalk, "serif")
    _letters(p, "f = 1/T", -0.72, -0.014, 1.81, 0.14, YELLOW, "serif")
    for a, b in [((-0.12, 1.09), (-0.12, 1.81)), ((0.04, 1.45), (-1.58, 1.45))]:
        _lead(p, [(x, -0.013, z) for x, z in (a, b)], chalk)
    _lead(p, [(-0.12 - t * 1.37, -0.011, 1.45 + 0.24 * np.sin(t * 4 * np.pi)) for t in np.linspace(0, 1, 45)], chalk, 0.009)
    p.b(0.72, 0.86, -0.01, 0.05, 0.93, 0.97, GREY, "rubber")
    p.b(-1.1, -1.02, 0.02, 0.035, 0.93, 0.944, chalk)


@piece(1.44, 0.76, 0.76)
def terminal_desk(p):
    """Power strip below a laminate bench. Monitor lead drops behind the desk."""
    p.b(-0.72, 0.72, -0.35, 0.35, 0.71, 0.74, ANY, "timber", 1)
    p.legs(0.65, 0.28, 0.71, GREY, 0.045)
    p.b(-0.66, 0.66, 0.25, 0.31, 0.39, 0.51, GREY, "metal")
    p.b(0.39, 0.60, -0.28, 0.20, 0.0, 0.46, DARK, "metal")
    for h in (0.31, 0.35, 0.39):
        p.b(0.41, 0.58, -0.284, -0.28, h, h + 0.008, SCREEN, "rubber", sides="y")
    p.b(0.50, 0.54, -0.285, -0.28, 0.23, 0.24, TEAL, "lamp", sides="y")
    _lead(p, [(0, 0.08, 0.87), (-0.11, 0.24, 0.76), (-0.17, 0.354, 0.75),
              (-0.21, 0.363, 0.60), (-0.12, 0.31, 0.44)], DARK, 0.009)


@piece(0.55, 0.30)
def editor(p):
    computer(p)
    p.b(-0.25, -0.16, 0.045, 0.049, 0.12, 0.40, INK, "paint", sides="y")
    for k in range(14):
        x = -0.14 + (k % 4) * 0.018
        z = 0.38 - 0.017 * k
        p.b(x, x + 0.07 + (k * 7 % 10) * 0.021, 0.044, 0.047, z, z + 0.006,
            (TEAL, WHITE, STEEL, YELLOW)[k % 4], "gloss", sides="y")


@piece(1.8, 0.88, 0.87)
def scope_bench(p):
    """An oscilloscope, a dc supply, a board under test and a pair of probes on an anti-static mat."""
    p.legs(0.82, 0.36, 0.83, GREY, 0.05)
    p.b(-0.90, 0.90, -0.44, 0.44, 0.83, 0.87, ANY, "gloss", 1)
    p.b(-0.84, 0.84, 0.32, 0.36, 0.51, 0.68, GREY, "metal")
    p.b(-0.73, -0.12, -0.39, -0.08, 0.87, 1.20, WHITE, "metal")
    p.b(-0.42, -0.16, -0.083, -0.071, 0.91, 1.16, SCREEN, "gloss")
    trace = (0.24, 0.75, 0.10)
    _lead(p, [(-0.18 - t * 0.22, -0.068, 1.03 + 0.062 * np.sin(4 * np.pi * t)) for t in np.linspace(0, 1, 23)], trace, 0.004)
    p.b(0.06, 0.41, -0.39, -0.07, 0.87, 1.09, GREY, "metal")
    p.b(0.18, 0.38, -0.071, -0.063, 0.98, 1.055, SCREEN, "gloss")
    for x in (-0.65, -0.56, -0.47, 0.12):
        for z in (0.94, 1.035):
            p.tube((x, -0.08, z), (x, -0.046, z), 0.024, DARK, sides=8)
            p.b(x - 0.015, x + 0.015, -0.049, -0.044, z - 0.015, z + 0.015, STEEL)
    p.b(-0.44, 0.35, -0.02, 0.40, 0.87, 0.874, TEAL, "rubber", sides="Z")
    p.b(-0.15, 0.09, 0.07, 0.24, 0.874, 0.89, (0.02, 0.12, 0.05))
    for x in (-0.12, -0.05, 0.02):
        p.b(x, x + 0.05, 0.10, 0.18, 0.89, 0.908, SCREEN)
    for x, end, c in ((-0.59, -0.10, DARK), (0.32, 0.06, RED)):
        _lead(p, [(x, -0.07, 0.913), (x, 0.03, 0.90), (x * 0.8, 0.27, 0.89),
                  (x * 0.5, 0.31, 0.89), (end, 0.22, 0.90)], c, 0.008)


@piece(1.0, 0.12, 1.0)
def process_window(p):
    """Clear viewing panel. Only the seals, frosting, reflections and strips on the pane are opaque."""
    p.b(-0.5, 0.5, -0.06, 0.06, 0, 0.29, WHITE, "metal")
    p.b(-0.5, 0.5, -0.06, 0.06, 0.87, 1, WHITE, "metal")
    for x in (-0.49, 0.49):
        p.b(x - 0.01, x + 0.01, -0.05, 0.05, 0.29, 0.87, GREY, "metal")
    for z in (0.29, 0.856):
        p.b(-0.48, 0.48, -0.032, 0.032, z, z + 0.014, DARK, "rubber")
    for z in (0.388, 0.414, 0.431):
        p.b(-0.48, 0.48, -0.004, 0.004, z, z + 0.009, TEAL, "gloss", sides="yY")
    for x in (-0.42, -0.375):
        q = [(x, 0, 0.60), (x + 0.014, 0, 0.60), (x + 0.22, 0, 0.856), (x + 0.206, 0, 0.856)]
        p.quad(*q, (0.52, 0.59, 0.59), "gloss")
        p.quad(*q[::-1], (0.52, 0.59, 0.59), "gloss")


@piece(1.7, 1.06, 2.08)
def wafer_tool(p):
    """White enclosure, amber observation slit, ports and a stack light."""
    p.b(-0.83, 0.83, -0.51, 0.42, 0, 2.07, WHITE, "metal")
    p.b(-0.81, 0.81, 0.42, 0.47, 0.08, 0.88, STEEL, "metal")
    p.b(-0.81, 0.81, 0.42, 0.48, 1.86, 2.04, ANY, "metal", 1)
    p.b(-0.74, 0.24, 0.42, 0.45, 1.06, 1.77, DARK, "rubber")
    p.b(-0.69, 0.19, 0.45, 0.454, 1.10, 1.73, (0.37, 0.15, 0.012), "gloss")
    p.b(0.34, 0.75, 0.42, 0.48, 1.21, 1.56, INK, "gloss")
    for x in (0.40, 0.54, 0.68):
        p.b(x - 0.035, x + 0.035, 0.42, 0.47, 1.09, 1.15, RED if x < 0.5 else TEAL)
    for k in range(8):
        z = 0.35 + k * 0.045
        p.b(-0.69, -0.15, 0.47, 0.475, z, z + 0.018, GREY, "metal", sides="Y")
    for i, c in enumerate((DARK, TEAL, YELLOW, RED)):
        p.round(-0.70, 0.3, 2.07 + i * 0.07, 2.14 + i * 0.07, 0.042, c, "gloss")


def _board(p, side):
    """Only mount a board on a straight stretch of wall clear of doors and windows."""
    width, depth, at, look = p.faced(side)
    for fraction in (0.5, 0.32, 0.68):
        x = width * fraction
        if any(p.shape.boundary.distance(Point(*at(t, 0))) > 0.045 for t in (x - 1.8, x, x + 1.8)):
            continue
        u, v = at(x, 0.071)
        if any(box(*window).distance(Point(u, v)) < 1.82 for window in p.windows):
            continue
        if p.put("chalk_plot", u, v, look + 180):
            if p.high >= 2.8:
                p.put("projector", *at(x, min(depth / 2, 3.5)), look, z=p.high, loose=True)
            return True
    return False


def lab(p):
    electronics = p.room.kind == "circuits"
    side = "left" if p.wide > p.deep else "far"
    width, depth, at, look = p.faced(side)
    if not _board(p, side):
        _board(p, "right" if side == "left" else "left")
    p.put("lectern", *at(1.1, 1.12), look + 180)
    pitch = 1.8 if electronics else 1.44
    count = max(1, int((width - 1.4) / pitch))
    aisle = 1.2 if count >= 3 else 0
    count = max(1, int((width - 1.4 - aisle) / pitch))
    left = (width - count * pitch - aisle) / 2
    rows = max(1, int((depth - 2.3) / 1.8))
    for j in range(rows):
        q = 2.1 + (depth - 2.55) * (j + 0.5) / rows
        for i in range(count):
            x = left + pitch * (i + 0.5) + (aisle if i >= count // 2 else 0)
            if electronics:
                if p.put("scope_bench", *at(x, q), look + 180, p.pick([TEAL, GREY, INK])):
                    p.put("stool", *at(x, q + 0.72), look, DARK)
                    if p.chance(0.55):
                        p.put(p.pick(["papers", "pens", "books"]), *at(x - 0.63, q + 0.15), look, z=0.871, loose=True)
            elif p.put("terminal_desk", *at(x, q), look, p.style["top"]):
                p.put("editor" if p.chance(0.42) else "computer", *at(x, q), look, z=0.741, loose=True)
                if p.chance(0.32):
                    p.put(p.pick(["bottle", "papers", "pens"]), *at(x - 0.5, q), look, p.style["seat"], z=0.741, loose=True)
                p.put("office_chair", *at(x, q + 0.71), look, p.style["cloth"])
    p.row("cabinet" if electronics else "rack", "door", 0.25, most=2)
    p.put("basket", p.x1 - 0.20, p.y0 + 0.20)


def wafer_lab(p):
    """The visitor aisle is in front of the windows. Leave a full passage at the right end."""
    if p.deep > 5 and p.wide > 4.5:
        total = p.wide - 1.65
        bays = max(1, round(total / 1.48))
        for k in range(bays):
            p.put("process_window", p.x0 + total * (k + 0.5) / bays, p.y0 + 1.95, scale=(total / bays, 1, p.high))
    p.row("wafer_tool", "far", 0.45, gap=0.42, middle=True, colour=TEAL)
    p.row("instrument", "left", 2.6, p.deep - 1.75, gap=0.48)
    p.row("switchboard", "right", 3.25, p.deep - 1.5, most=2)
    p.row("lockers", "door", 0.25, p.wide - 1.75, most=3)
    if p.deep > 7.5:
        p.row("wafer_tool", "door", 2.65, p.wide - 2.2, gap=0.55, middle=True, off=3.4, colour=BLUE)


@piece(1.86, 0.60, 1.06)
def campus_cycle(p):
    """A commuter's step-through bicycle with chain guard, carrier and a kickstand."""
    hub, seat, crank, stem = (-0.57, 0, 0.33), (-0.20, 0, 0.83), (-0.08, 0, 0.30), (0.42, 0, 0.76)
    for x in (-0.57, 0.57):
        ring = [(x + 0.31 * np.sin(a), 0, 0.33 + 0.31 * np.cos(a)) for a in np.linspace(0, 2 * np.pi, 21)]
        _lead(p, ring, DARK, 0.023)
        for point in ring[::2]:
            p.tube((x, 0, 0.33), point, 0.003, STEEL, sides=3)
    for a, b in ((hub, seat), (seat, crank), (crank, hub), (crank, stem), (stem, (0.57, 0, 0.33)),
                 ((-0.15, 0, 0.53), (0.25, 0, 0.59)), ((0.25, 0, 0.59), stem), (stem, (0.38, 0, 1.0))):
        p.tube(a, b, 0.022, TEAL)
    p.tube((0.38, -0.28, 1.0), (0.38, 0.28, 1.0), 0.018, DARK)
    p.tube(crank, (-0.20, 0.20, 0), 0.012, DARK)
    p.b(-0.32, -0.11, -0.09, 0.09, 0.82, 0.88, DARK, "rubber")
    p.b(-0.60, -0.03, 0.02, 0.06, 0.25, 0.35, STEEL, "metal")
    p.b(-0.82, -0.39, -0.10, 0.10, 0.68, 0.70, GREY, "metal")
    p.tube(hub, (-0.68, 0, 0.68), 0.011, GREY)


def gathering(p):
    from . import furnish as F
    p.row("campus_cycle", "left", 0.15, most=2, gap=0.1)
    p.row("vending", "right", 0.15, most=1, colour=p.pick([TEAL, RED, BLUE]))
    p.row("bins", "door", 0.1, most=1)
    F.lounge(p)


def _stall(p, name, menu):
    food_counter(p)
    for x in (-0.96, 0.96):
        p.b(x - 0.02, x + 0.02, -0.23, -0.19, 1.38, 2.23, STEEL, "metal")
    p.b(-1.0, 1.0, -0.26, -0.14, 1.77, 2.34, ANY, "gloss", 1)
    p.b(-0.98, 0.98, -0.14, -0.128, 1.80, 1.99, WHITE, "gloss")
    _letters(p, name, 0, -0.135, 2.025, 0.26, WHITE)
    _letters(p, menu, 0, -0.122, 1.82, 0.14, INK)


@piece(2.0, 1.0, 1.39)
def rice_stall(p):
    _stall(p, "竹湖便當", "滷排骨　蔥油雞　時蔬")


@piece(2.0, 1.0, 1.39)
def soup_stall(p):
    _stall(p, "今日湯麵", "餛飩麵　米粉湯　乾麵")


@piece(2.0, 1.0, 1.39)
def brunch_stall(p):
    _stall(p, "晨間小站", "蛋餅　蘿蔔糕　鮮豆漿")


def food(p):
    """Colour-coded stalls behind a queueing space, with a wider aisle between pairs of tables."""
    side = "far" if p.wide >= p.deep else "left"
    width, depth, at, look = p.faced(side)
    choices = [("rice_stall", RUST), ("soup_stall", TEAL), ("brunch_stall", BLUE)]
    offset = 2 if p.room.kind == "dorm_food" else p.storey.level.floor - 1
    count = min(7, int((width - 1.0) // 2.4))
    stalls = 0
    for k in range(count):
        x = width / 2 + (k - (count - 1) / 2) * 2.38
        stall, colour = choices[(k + offset) % 3]
        if depth > 5.8 and p.put(stall, *at(x, 1.75), look + 180, colour):
            stalls += 1
            p.put("cooler" if (k + offset) % 3 == 2 else "range", *at(x, 0.49), look + 180)
    start = 4.0 if stalls else 0.75
    cols, rows = int((width - 1.5) / 2.56), int((depth - start - 1.25) / 2.36)
    for i in range(cols):
        for j in range(rows):
            x = 0.75 + (i + 0.5) * (width - 1.5) / cols
            q = start + (j + 0.5) * (depth - start - 1.25) / rows
            p.put("canteen_table", *at(x, q), look + 90 * (offset % 2), p.style["top"])
    if min(width, depth) > 4:
        p.row("vending", "door", 0.18, most=1, colour=p.pick([TEAL, BLUE, RUST]))
        p.put("bins", p.x1 - 0.66, p.y0 + 0.36)
        p.put("plant", p.x1 - 0.32, p.y1 - 0.32)


@piece(2.0, 0.16, 1.0)
def library_post(p):
    for x in (-0.84, 0.84):
        p.b(x - 0.04, x + 0.04, -0.075, 0.075, 0, 2.28, GREY, "metal")
    p.b(-1.0, 1.0, -0.07, 0.07, 1.76, 2.33, INK)
    _letters(p, "浩然圖書館", 0, 0.075, 1.93, 0.24, WHITE)


@piece(1.6, 0.15, 1.0)
def night_post(p):
    p.b(-0.8, 0.8, -0.07, 0.07, 0, 1.64, OAK, "timber")
    _letters(p, "24K 自習區", 0, 0.074, 1.10, 0.21, WHITE)
    _letters(p, "離席請帶走物品", 0, 0.074, 0.84, 0.13, WHITE)


def haoran(p):
    from . import furnish as F
    x = (p.x0 + p.x1) / 2
    y = p.y0 + p.deep * 0.52
    count = min(4, int((p.wide - 2.8) // 2.4))
    for k in range(count):
        q = x + (k - (count - 1) / 2) * 2.4
        if p.put("counter", q, y, 180, OAK):
            p.put("computer", q - 0.25, y, 180, z=1.071, loose=True)
            p.put("office_chair", q, y + 0.82, 180, p.style["cloth"])
    p.put("library_post", x, y + 2.15, 180)
    for sign in (-1, 1):
        p.put("plant", x + sign * (1.2 * count + 0.55), y)
        p.put("ring_sofa", x + sign * 3.45, y - 3.6, 0, p.style["cloth"])
    if p.deep > 11:
        F._tables(p, p.x0 + 0.9, y + 3.4, p.x1 - 0.9, p.y1 - 0.4, 1)


def night_study(p):
    from . import furnish as F
    p.against("night_post", "door", 1.5)
    p.row("vending", "door", 2.65, most=2, colour=TEAL)
    p.row("bins", "door", 5.3, most=1)
    F._tables(p, p.x0 + 0.5, p.y0 + 2.5, p.x1 - 0.5, p.y1 - 0.5)


def _ramp(p, at, left, right, a, b, low, high):
    points = [(*(p.o + p.u * x + p.n * y), z) for s, q, z in
              ((left, a, low), (right, a, low), (right, b, high), (left, b, high)) for x, y in [at(s, q)]]
    p.storey.sheet.block(points[::-1])  # faced() looks towards decreasing q


def tribune(p, side, start, rows, seats, breaks, rise, colour, *, pitch=0.93, base=0.0, trim=0):
    """Rows of folding seats on stepped floors. A smooth collision surface runs below the feet. With a base they are a
    balcony: a slab from wall to wall that rises to the doors behind it."""
    from .furnish import block
    width, depth, at, look = p.faced(side)
    aisle = 1.2
    span = sum(seats) * 0.56 + (len(seats) - 1) * aisle + 2 * aisle
    left, right = (width - span) / 2, (width + span) / 2
    floor = (0.12, 0.08, 0.065)
    z, q, steps = base, start, []
    for j in range(rows):
        length = pitch + (1.15 if j + 1 in breaks else 0.0)
        if q + length > depth - 1.35:
            break
        step = rise * (0.5 if j < 6 and 6 in breaks else 1.0)
        if z > 0:
            edges = (0.0, width) if base else (left, right)
            block(p, at, (edges[0], q, z - 0.45 if base else 0.0), (edges[1], q + length, z), floor, "carpet", solid=False, sides="yZ")
            steps.append((q, q + length, z))
            if base:
                block(p, at, (0.0, q, z - 0.47), (width, q + length, z - 0.44), (0.62, 0.60, 0.55), "paint", solid=False, sides="z")
            block(p, at, (left, q, z), (right, q + 0.035, z + 0.006), OAK, "timber", solid=False, sides="Z")
        end = z + step if j + 1 < rows else z
        _ramp(p, at, left, right, q, q + pitch, z, end)
        if length > pitch:
            _ramp(p, at, left, right, q + pitch, q + length, end, end)
        x = left + aisle
        for i, n in enumerate(seats):
            for k in range(n):
                if j < trim and (i == 0 and k == 0 or i == len(seats) - 1 and k == n - 1):
                    continue
                p.put("hall_seat", *at(x + 0.56 * (k + 0.5), q + pitch / 2), look, colour, z=z, loose=True)
            x += n * 0.56 + aisle
        q += length
        z = end
    if base:
        return q, z
    # Solid panels beside and behind the rows, so that nobody gets below them or falls off the higher ones.
    for a, b, high in steps:
        for x in (left - 0.065, right):
            block(p, at, (x, a, 0.0), (x + 0.065, b, high + (0.65 if high > 0.32 else 0.03)), OAK, "timber", solid=high > 0.32)
    if z > 0.32:
        block(p, at, (left - 0.065, q, 0.0), (right + 0.065, q + 0.06, z + 0.65), OAK, "timber")
    return q, z


def _front(p):
    """Prefer a short end without entrances. Leave the perimeter free around the rostra."""
    edges = {"left": (0, p.x0), "right": (0, p.x1), "door": (1, p.y0), "far": (1, p.y1)}
    def score(side):
        axis, edge = edges[side]
        doors = sum(abs(d[0][axis] - edge) < 1.8 for d in p.doors)
        return p.faced(side)[1] - 100 * doors + (0.1 if side == "far" else 0)
    return max(edges, key=score)


def chalk_hall(p):
    side = _front(p)
    width, depth, at, look = p.faced(side)
    _board(p, side)
    p.put("lectern", *at(1.45, 1.25), look + 180)
    n = int((width - 4.5) / 1.12)
    rows = int((depth - 4.1) / 1.0)
    if n > 0 and rows > 0:
        tribune(p, side, 2.7, rows, (n, n), (), min(0.115, (p.high - 2.20) / rows), p.style["seat"], pitch=1.0)


def _balcony(p, side, depth_of_rows: int, high: float, colour) -> None:
    """Rows above the back of the hall, behind them an aisle at the height of the doors of that storey."""
    from .furnish import block
    width, depth, at, look = p.faced(side)
    pitch, aisle, rise = 0.93, 1.5, 0.30
    base, start = high - rise * (depth_of_rows - 1), depth - aisle - depth_of_rows * pitch
    n = int((width - 4.8) / 0.56) // 3
    tribune(p, side, start, depth_of_rows, (n, n, n), (), rise, colour, pitch=pitch, base=base)
    block(p, at, (0.0, depth - aisle, high - 0.45), (width, depth, high), (0.12, 0.08, 0.065), "carpet", sides="Z")
    block(p, at, (0.0, depth - aisle, high - 0.46), (width, depth, high - 0.45), (0.62, 0.60, 0.55), "paint", solid=False, sides="z")
    block(p, at, (0.0, start - 0.14, base - 0.62), (width, start, base + 0.86), OAK, "acoustic", sides="xXyYZz")
    block(p, at, (0.0, start - 0.17, base + 0.86), (width, start + 0.03, base + 0.92), DARK, "timber", solid=False, sides="yYZz")


def concert(p):
    from .furnish import _stage, block
    small = p.room.kind == "studio_stage"
    gallery = [hole for hole in p.room.holes if hole[5]]  # doors on an upper storey: the stage stands opposite
    side = _front(p)
    if gallery:
        x, y = p._point(gallery[0][0])
        side = max(("left", "right", "door", "far"), key=lambda s: {"left": x - p.x0, "right": p.x1 - x, "door": y - p.y0, "far": p.y1 - y}[s])
    width, depth, at, look = p.faced(side)
    wide = min(width - 1.0, 13.8 if small else 26.0)
    stage = min(8.0, depth * 0.30)
    start = stage + 2.25
    offset = (width - wide) / 2
    _stage(p, lambda x, y: at(offset + x, y), wide, stage)
    if small:
        block(p, at, (width / 2 - 4.5, 0, 0.90), (width / 2 + 4.5, stage, 0.914), DARK, "timber", solid=False)
    block(p, at, (offset, 0.03, 0.90), (width - offset, 0.18, p.high - 0.1), DARK, "acoustic", solid=False)
    p.put("canvas", *at(width / 2, 0.24), look + 180, scale=(2.3, 1, 2.0) if small else (4.0, 1, 3.1), loose=True)
    p.put("grand_piano", *at(width / 2 - wide * 0.21, stage * 0.43), look + 180, z=0.914 if small else 0.9, loose=True)
    p.put("lectern", *at(width / 2 + wide * 0.25, stage * 0.83), look + 180, z=0.914 if small else 0.9, loose=True)
    red = (0.22, 0.016, 0.024) if small else p.style["seat"]
    if small:
        n = min(9, int((width - 6.1) / 1.12))
        tribune(p, side, start, 13, (n, n), (7,), 0.15, red, pitch=0.86, trim=1)
    else:
        n = min(13, int((width - 7.0) / 1.68))
        tribune(p, side, start, 26, (n, n + 1, n), (6, 16), 0.135, red, trim=5)
        if gallery:
            _balcony(p, side, 10, gallery[0][3], red)


def games(p):
    from . import furnish as F
    F.court(p)
    # A second set of markings for the volleyball team on the main court.
    if min(p.wide, p.deep) < 37 and max(p.wide, p.deep) > 21:
        x, y = (p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2
        flat = p.wide > p.deep
        lines = [(q, -4.5, q + 0.05, 4.5) for q in (-3, 0, 3)]
        F._lines(p, x, y, 18 if flat else 9, 9 if flat else 18, RUST, lines if flat else [(b, a, d, c) for a, b, c, d in lines])
    p.row("bench", "door", 1.4, most=4, gap=0.4)


def practice(p):
    from . import furnish as F
    F.badminton(p)
    p.row("bench", "door", 1.4, most=4, gap=0.4)


MAKE = {"code_lab": lab, "circuits": lab, "wafer_lab": wafer_lab, "chalk_hall": chalk_hall,
        "studio_stage": concert, "concert": concert, "food_hall": food, "dorm_food": food, "club_hall": gathering,
        "commons_dorm": gathering, "haoran": haoran, "night_study": night_study, "games": games, "practice": practice}
SPREAD = {"food_hall", "dorm_food", "night_study"}
