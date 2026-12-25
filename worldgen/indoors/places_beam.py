"""The hall of the tandem accelerator of 清大.

After the plan, the tank and the control desk on the page of the accelerator laboratory (acc.site.nthu.edu.tw): a source of
ions, a magnet that turns them into the line, a blue pressure tank seven metres long, lenses, a magnet that turns the beam
by a right angle, and chambers in which it meets the samples.
"""

from __future__ import annotations

import numpy as np

from .pieces import DARK, STEEL, piece
from .places_reactor import BLACK, YELLOW, Hall, _frame
from .programme import ROOMS as STANDARD

BLUE, PALE_BLUE, PANEL, COPPER = (0.035, 0.13, 0.36), (0.13, 0.26, 0.42), (0.56, 0.50, 0.36), (0.42, 0.17, 0.07)
BEAM = 1.42  # height of the line above the floor
ROOMS = {"beam_hall": dict(STANDARD["hallroom"], name="加速器大廳", floor="epoxy", ceiling="paint", paint=(0.60, 0.60, 0.57))}
VIEWS = {"beam_hall"}


# ---------------------------------------------------------------- pieces: the beam runs along x at the height BEAM

def _round(p, x0, x1, r, colour, material="metal", y=0.0, z=BEAM, sides=20) -> None:
    p.tube((x0, y, z), (x1, y, z), r, colour, material, sides)


def _flange(p, x, r, y=0.0, z=BEAM, bolts: int = 8) -> None:
    _round(p, x - 0.012, x + 0.012, r, STEEL, "metal", y, z, 18)
    for t in np.arange(bolts) * 2 * np.pi / bolts:
        p.b(x - 0.022, x + 0.022, y + 0.82 * r * np.cos(t) - 0.006, y + 0.82 * r * np.cos(t) + 0.006, z + 0.82 * r * np.sin(t) - 0.006, z + 0.82 * r * np.sin(t) + 0.006, DARK, "metal", sides="xXyYZ")


@piece(7.3, 1.95, 2.4)
def tandem(p):
    """The tank of the tandem on its blue frame, gas pipes on its back, its ends screwed on."""
    a = np.linspace(0, 2 * np.pi, 32, endpoint=False)
    ring = lambda x, r: [(x, r * np.cos(t), BEAM + r * np.sin(t)) for t in a]
    p.skin([ring(-3.32, 0.90), ring(3.32, 0.90)], 0.0, PALE_BLUE, "gloss", closed=True)
    for side in (-1, 1):
        rows = [ring(side * 3.32, 0.90), ring(side * 3.32, 0.99), ring(side * 3.40, 0.99), ring(side * 3.40, 0.86), ring(side * 3.50, 0.80), ring(side * 3.56, 0.60), ring(side * 3.60, 0.14)]
        p.skin(rows if side > 0 else rows[::-1], 0.0, BLUE, "gloss", closed=True)
        for t in np.arange(24) * np.pi / 12:
            y, z = 0.945 * np.cos(t), BEAM + 0.945 * np.sin(t)
            p.b(side * 3.36 - 0.075, side * 3.36 + 0.075, y - 0.014, y + 0.014, z - 0.014, z + 0.014, DARK, "metal", sides="xXyYZz")
        _flange(p, side * 3.62, 0.13)
        for t in (0.7, 2.4, 4.4):  # little windows and gauges
            y, z = 0.5 * np.cos(t), BEAM + 0.5 * np.sin(t)
            p.tube((side * 3.55, y, z), (side * 3.63, y, z), 0.07, STEEL, "metal", 14)
            p.tube((side * 3.631, y, z), (side * 3.635, y, z), 0.05, (0.62, 0.62, 0.56) if t > 1 else (0.02, 0.03, 0.03), "gloss", 14)
        p.b(side * 3.405 - 0.004, side * 3.405 + 0.004, -0.16, 0.12, BEAM + 0.52, BEAM + 0.62, (0.52, 0.03, 0.02), "gloss")
    for x in (-2.5, -0.85, 0.85, 2.5):
        p.b(x - 0.06, x + 0.06, -0.80, 0.80, 0.10, 0.62, BLUE, "gloss")
        for y in (-0.72, 0.72):
            p.b(x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0, 1.0, BLUE, "gloss")
    for y in (-0.72, 0.72):
        p.b(-3.0, 3.0, y - 0.05, y + 0.05, 0.10, 0.22, BLUE, "gloss")
    p.tube((-2.9, 0.42, BEAM + 0.93), (2.6, 0.42, BEAM + 0.93), 0.055, BLUE, "gloss", 12)
    for x in (-2.9, -0.3, 2.6):
        p.tube((x, 0.42, BEAM + 0.93), (x, 0.34, BEAM + 0.80), 0.055, BLUE, "gloss", 12)
        p.tube((x - 0.03, 0.42, BEAM + 0.93), (x + 0.03, 0.42, BEAM + 0.93), 0.10, BLUE, "gloss", 14)
    p.tube((1.5, -0.30, BEAM + 0.82), (1.5, -0.30, BEAM + 1.02), 0.20, BLUE, "gloss", 18)
    p.tube((1.5, -0.30, BEAM + 1.02), (1.5, -0.30, BEAM + 1.06), 0.25, PALE_BLUE, "gloss", 18)
    p.front(-1.0, -0.66, 0.905, BEAM - 0.17, BEAM + 0.17, "sign", 3)


@piece(1.35, 1.35, 1.95)
def dipole(p):
    """A magnet that turns the beam: two poles, a yoke, copper coils."""
    p.legs(0.52, 0.52, 0.92, BLUE, 0.05, "gloss")
    p.b(-0.60, 0.60, -0.60, 0.60, 0.88, 1.18, BLUE, "gloss")
    p.b(-0.60, 0.60, -0.60, 0.60, 1.66, 1.93, BLUE, "gloss")
    p.b(-0.60, 0.60, -0.60, -0.36, 1.18, 1.66, BLUE, "gloss")
    for z in (1.18, 1.50):
        p.pad(-0.58, 0.58, -0.33, 0.58, z, z + 0.15, 0.05, COPPER, "gloss")
    p.b(-0.62, 0.62, -0.32, 0.62, BEAM - 0.05, BEAM + 0.05, STEEL, "metal")
    for x in (-0.40, 0.0, 0.40):
        p.wire([(x, 0.60, 1.24), (x, 0.66, 1.30), (x, 0.66, 1.52), (x, 0.60, 1.58)], 0.012, (0.45, 0.06, 0.03), "rubber", 6)


@piece(0.62, 0.70, 1.75)
def quadrupole(p):
    """A lens for the beam: four coils around the pipe, on a stand."""
    p.legs(0.22, 0.24, 1.08, (0.28, 0.29, 0.30), 0.04)
    p.b(-0.28, 0.28, -0.30, 0.30, 1.06, 1.10, (0.28, 0.29, 0.30), "metal")
    for x in (-0.15, 0.15):
        a = np.arange(8) * np.pi / 4 + np.pi / 8
        rim = lambda s, r: [(s, r * np.cos(t), BEAM + r * np.sin(t)) for t in a]
        p.skin([rim(x - 0.10, 0.10), rim(x - 0.10, 0.33), rim(x + 0.10, 0.33), rim(x + 0.10, 0.10)], 0.0, YELLOW, "gloss", closed=True)
        for t in np.arange(4) * np.pi / 2 + np.pi / 4:
            y, z = 0.17 * np.cos(t), BEAM + 0.17 * np.sin(t)
            p.tube((x - 0.125, y, z), (x + 0.125, y, z), 0.058, COPPER, "gloss", 10)
    _round(p, -0.31, 0.31, 0.042, STEEL, sides=14)


@piece(0.55, 0.60, 1.6)
def pump_cross(p):
    """A pump below the line, a valve and a gauge above it."""
    p.legs(0.22, 0.24, 0.55, (0.28, 0.29, 0.30), 0.035)
    p.b(-0.25, 0.25, -0.27, 0.27, 0.53, 0.57, (0.28, 0.29, 0.30), "metal")
    p.lathe(0, 0, [(0.12, 0.57), (0.14, 0.60), (0.14, 0.92), (0.17, 0.94), (0.17, 0.99), (0.075, 1.00), (0.075, 1.30)], STEEL, "metal", 18)
    _round(p, -0.275, 0.275, 0.075, STEEL, sides=18)
    _flange(p, -0.20, 0.12), _flange(p, 0.20, 0.12)
    p.tube((0, 0, BEAM + 0.06), (0, 0, BEAM + 0.20), 0.05, STEEL, "metal", 14)
    p.b(-0.06, 0.06, -0.05, 0.05, BEAM + 0.20, BEAM + 0.34, (0.05, 0.05, 0.055), "gloss")
    p.wire([(0.05, -0.03, BEAM + 0.27), (0.13, -0.10, BEAM + 0.22), (0.17, -0.15, BEAM), (0.16, -0.17, 0.80), (0.19, -0.20, 0.58)], 0.007, DARK, "rubber", 5)


@piece(1.1, 1.1, 1.85)
def target_chamber(p):
    """A steel drum in which the beam meets the sample, with windows, detectors and a flask of cold nitrogen."""
    p.legs(0.36, 0.36, 1.02, (0.28, 0.29, 0.30), 0.05)
    p.b(-0.42, 0.42, -0.42, 0.42, 1.0, 1.06, (0.28, 0.29, 0.30), "metal")
    p.lathe(0, 0, [(0.40, 1.06), (0.43, 1.07), (0.43, 1.11), (0.36, 1.12), (0.36, 1.66), (0.43, 1.67), (0.43, 1.73), (0.10, 1.74), (0.10, 1.80), (0.0, 1.80)], STEEL, "metal", 26)
    for t in np.arange(12) * np.pi / 6:
        p.b(0.395 * np.cos(t) - 0.012, 0.395 * np.cos(t) + 0.012, 0.395 * np.sin(t) - 0.012, 0.395 * np.sin(t) + 0.012, 1.73, 1.755, DARK, "metal", sides="xXyYZ")
    for t, r in ((np.pi / 2, 0.11), (0.9, 0.07), (2.4, 0.07), (-np.pi / 2, 0.09)):
        d = np.array([np.cos(t), np.sin(t), 0])
        p.tube(0.33 * d + (0, 0, BEAM), 0.47 * d + (0, 0, BEAM), r, STEEL, "metal", 16)
        p.tube(0.47 * d + (0, 0, BEAM), 0.49 * d + (0, 0, BEAM), r * 1.45, STEEL, "metal", 16)
        p.tube(0.491 * d + (0, 0, BEAM), 0.496 * d + (0, 0, BEAM), r * 0.8, (0.02, 0.03, 0.035), "gloss", 16)
    _round(p, -0.55, -0.34, 0.05, STEEL, sides=16)
    p.lathe(0.14, 0.12, [(0.09, 1.80), (0.10, 1.82), (0.10, 2.08), (0.04, 2.12), (0.04, 2.18), (0.0, 2.18)], (0.50, 0.51, 0.52), "metal", 16)


@piece(1.9, 1.4, 2.0)
def ion_source(p):
    """In a cage of its own: rings that hold off the voltage, a bright ball, the bottle of gas."""
    p.legs(0.80, 0.55, 0.80, (0.28, 0.29, 0.30), 0.05)
    p.b(-0.90, 0.90, -0.62, 0.62, 0.78, 0.84, (0.30, 0.31, 0.32), "metal")
    p.b(-0.82, -0.12, -0.42, 0.42, 0.84, 1.78, (0.46, 0.47, 0.46), "gloss")
    for k in range(5):
        p.b(-0.72, -0.22, 0.42, 0.425, 1.02 + 0.13 * k, 1.05 + 0.13 * k, DARK, "gloss", sides="Y")
    p.b(-0.60, -0.36, 0.42, 0.43, 1.62, 1.72, (0.55, 0.05, 0.03), "gloss", sides="Y")
    for k in range(7):  # insulators between rings
        x = -0.10 + 0.115 * k
        _round(p, x, x + 0.03, 0.27, STEEL, sides=22)
        _round(p, x + 0.03, x + 0.115, 0.20, (0.58, 0.53, 0.42), "gloss", sides=22)
    _round(p, 0.70, 0.95, 0.05, STEEL, sides=14)
    for y in (-0.48, 0.48):
        for x in (-0.75, 0.80):
            p.lathe(x, y, [(0.03, 0.84), (0.03, 1.86), (0.075, 1.88), (0.095, 1.94), (0.075, 2.0), (0.0, 2.03)], (0.58, 0.58, 0.60), "metal", 14)
    p.lathe(-0.55, -0.52, [(0.07, 0.84), (0.075, 0.86), (0.075, 1.38), (0.03, 1.46), (0.03, 1.52), (0.0, 1.52)], (0.05, 0.22, 0.10), "gloss", 14)


@piece(2.5, 1.0, 1.85)
def blue_racks(p):
    """From here the accelerator is driven: four bays of blue steel with cream panels, a shelf to write on, screens."""
    p.b(-1.25, 1.25, 0.05, 0.50, 0, 0.72, BLUE, "gloss")
    p.b(-1.25, 1.25, -0.48, 0.05, 0.70, 0.75, BLUE, "gloss")
    for x in (-1.22, 1.18):
        p.b(x, x + 0.04, -0.45, 0.05, 0, 0.70, BLUE, "gloss")
    turn = np.random.default_rng(6)
    for k in range(4):
        x0 = -1.25 + 0.625 * k
        for x in (x0, x0 + 0.585):
            p.b(x, x + 0.04, 0.05, 0.50, 0.75, 1.85, BLUE, "gloss")
        p.b(x0, x0 + 0.625, 0.05, 0.50, 1.81, 1.85, BLUE, "gloss")
        p.b(x0 + 0.04, x0 + 0.585, 0.09, 0.48, 0.75, 1.81, (0.10, 0.11, 0.12), "gloss", sides="yXx")
        z = 0.77
        while z < 1.76:
            high = [0.13, 0.18, 0.26][turn.integers(3)]
            high = min(high, 1.80 - z)
            dark = turn.random() < 0.25
            p.b(x0 + 0.045, x0 + 0.58, 0.072, 0.09, z, z + high - 0.008, (0.09, 0.095, 0.10) if dark else PANEL, "gloss", sides="xXyZz")
            if dark and high > 0.17:
                p.rear(x0 + 0.10, x0 + 0.34, 0.070, z + 0.02, z + high - 0.03, "screen", int(turn.integers(8, 14)), "screen")
            for i in range(int(turn.integers(3, 8))):
                x, h = x0 + 0.40 + 0.022 * i if dark else x0 + 0.09 + 0.062 * i, z + high * turn.uniform(0.3, 0.65)
                if turn.random() < 0.5:
                    p.tube((x, 0.072, h), (x, 0.052, h), 0.013, BLACK, "gloss", 10)
                else:
                    p.b(x - 0.008, x + 0.008, 0.062, 0.073, h - 0.008, h + 0.008, [(0.6, 0.05, 0.02), (0.1, 0.5, 0.1), (0.7, 0.45, 0.05)][turn.integers(3)], "lamp" if turn.random() < 0.5 else "gloss", sides="xXyZz")
            z += high
    p.tube((-0.98, 0.07, 1.42), (-0.98, 0.02, 1.42), 0.03, (0.62, 0.02, 0.015), "gloss", 14)
    p.lying(-0.95, -0.72, -0.40, -0.08, 0.752, "paper", 7), p.lying(-0.05, 0.18, -0.36, -0.04, 0.752, "paper", 2)
    p.b(0.36, 0.60, -0.34, -0.04, 0.75, 0.78, (0.55, 0.06, 0.05), "gloss"), p.b(-1.15, -0.98, -0.30, -0.06, 0.75, 0.82, (0.56, 0.53, 0.46), "paint")


# ---------------------------------------------------------------- the hall

def beam_hall(p) -> None:
    h = Hall(p)
    L, W = h.long, h.across
    if L < 24 or W < 11 or p.high < 3.6:
        from .furnish import hallroom
        hallroom(p)
        return
    line = min(4.3, W * 0.33)  # t of the line
    east, north, south = h.way(1, 0), h.way(0, 1), h.way(0, -1)
    side = lambda look: look - 90  # a piece whose x runs along a direction looks to the left of it
    put = lambda kind, s, t, look, colour=(1, 1, 1), **more: p.put(kind, *h.at(s, t), look, colour, **more)
    # A shield of concrete blocks between the tank and the place where the beam ends; the pipe goes through it.
    x = 15.5
    for t0, t1, z0, z1 in ((0.0, line - 0.4, 0, 2.6), (line + 0.4, W * 0.60, 0, 2.6), (line - 0.4, line + 0.4, 0, BEAM - 0.3), (line - 0.4, line + 0.4, BEAM + 0.3, 2.6)):
        h.prism([(x, t0), (x + 0.8, t0), (x + 0.8, t1), (x, t1)], z0, z1, (0.40, 0.395, 0.375), "concrete", top=(0.40, 0.395, 0.375))
    for t in np.arange(1.2, W * 0.60, 1.2):
        for s, d in ((x, -0.004), (x + 0.8, 0.004)):
            h.sheet.box((min(s, s + d), t - 0.01, 0), (max(s, s + d), t + 0.01, 2.6), (0.07, 0.07, 0.068), "concrete", frame=_frame(h, 0, 0), sides="xX")
    put("ion_source", 1.7, line + 2.2, side(h.way(1, -1)), loose=True)
    h.bar((2.4, line + 1.5, BEAM), (3.7, line + 0.2, BEAM), 0.05, STEEL, sides=14)
    put("dipole", 3.9, line, north, loose=True)
    put("quadrupole", 5.2, line, side(east)), put("tandem", 9.4, line, side(east))
    put("pump_cross", 13.6, line, side(east)), put("quadrupole", 14.6, line, side(east))
    corner = min(19.3, L - 6.5)
    put("dipole", corner, line, north, loose=True)
    h.bar((4.4, line, BEAM), (corner - 0.3, line, BEAM), 0.05, STEEL, sides=14)
    h.bar((corner, line + 0.4, BEAM), (corner, W - 2.4, BEAM), 0.05, STEEL, sides=14)
    h.bar((corner + 0.4, line, BEAM), (L - 2.3, line, BEAM), 0.05, STEEL, sides=14)
    put("quadrupole", corner, line + 1.6, side(north)), put("pump_cross", corner, line + 2.8, side(north)), put("target_chamber", corner, W - 2.0, side(north))
    put("quadrupole", corner + 1.7, line, side(east)), put("pump_cross", corner + 2.9, line, side(east)), put("target_chamber", L - 1.9, line, side(east))
    for s, t in ((3.9, line), (corner, line), (1.7, line + 2.2)):  # one walks around what was set down loosely
        for a, b in (((s - 0.7, t - 0.7), (s + 0.7, t - 0.7)), ((s + 0.7, t - 0.7), (s + 0.7, t + 0.7)), ((s + 0.7, t + 0.7), (s - 0.7, t + 0.7)), ((s - 0.7, t + 0.7), (s - 0.7, t - 0.7))):
            h.sheet.wall(h.spot(*a)[:2], h.spot(*b)[:2], 0.0, 1.9)
    for s0, s1, t in ((4.4, corner, line), (corner, L - 1.8, line)):  # nobody walks through the pipe
        h.sheet.wall(h.spot(s0, t)[:2], h.spot(s1, t)[:2], 0.0, 1.6)
    h.sheet.wall(h.spot(corner, line)[:2], h.spot(corner, W - 2.0)[:2], 0.0, 1.6)
    # Who drives it sits at the wall in front of the tank.
    put("blue_racks", 9.0, W - 0.9, north), put("blue_racks", 11.55, W - 0.9, north)
    for s in (8.5, 9.5, 11.2, 12.2):
        put("office_chair", s, W - 2.15, north + p.turn.uniform(-20, 20), (0.04, 0.05, 0.07), loose=True)
    put("computer", 11.4, W - 1.2, north, z=0.75, loose=True)
    for kind, s in (("rack", 5.6), ("rack", 6.3), ("switchboard", 4.4), ("cabinet", 13.6), ("bookcase", 14.6)):
        put(kind, s, W - 0.5, south)
    for kind, s in (("gas_bottle", 5.8), ("gas_bottle", 6.4), ("gas_bottle", 7.0), ("workbench", 8.8), ("store_shelf", 10.6), ("store_shelf", 11.8), ("lead_bricks", 13.5), ("tool_wall", 8.8)):
        put(kind, s, 0.5, north, loose=kind == "tool_wall")
    for kind, t in (("workbench", 1.3), ("rack", 7.0), ("rack", 7.7), ("table", 9.0), ("store_shelf", 10.6)):
        put(kind, L - 0.55, t, h.way(-1, 0))
    put("computer", L - 0.6, 9.0, h.way(-1, 0) + 180, z=0.745, loose=True)
    put("ladder", 12.4, line + 1.4, side(east)), put("stool", 8.4, line + 1.5, 20, loose=True), put("standing_fan", corner + 1.6, W - 1.0, 200, loose=True)
    for t in (line - 1.5, line + 1.5):  # trays for the cables, hung from the ceiling
        for s in np.arange(1.0, L - 0.5, 1.0):
            put("cable_tray", s, t, side(east), z=min(p.high, 4.6), loose=True)
        for s in np.arange(1.5, L - 0.5, 3.0) if p.high > 4.7 else ():
            for d in (-0.17, 0.17):
                h.bar((s, t + d, 4.2), (s, t + d, p.high), 0.006, STEEL, sides=4)
    for _ in range(3):
        p.hang("trefoil")
    p.hang("clock", scale=(1.6, 1, 1.6)), p.hang("wall_chart"), p.hang("wall_chart"), p.hang("warning"), p.hang("first_aid"), p.hang("poster"), p.hang("coats")
    p.spot("lockers"), p.spot("bins"), p.spot("carton")


MAKE = {"beam_hall": beam_hall}
