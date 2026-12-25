"""What the dormitories have in common: troughs of tiles to wash at, spin dryers, washing machines that take coins, letter boxes, desks between boards, kitchens for a whole storey.

After the photographs of the housing office of 清華 (sthousing.site.nthu.edu.tw/p/412-1254-3455.php).
"""

from __future__ import annotations

import numpy as np

from .pieces import ANY, ASH, CHERRY, DARK, OAK, STEEL, WALNUT, WHITE, _cell, _shell, _shower, piece

TILE = (0.56, 0.565, 0.55)


@piece(1.0, 0.62, 0.85)
def trough(p):
    """One metre of a long basin of white tiles, two taps and a strip of mirror."""
    p.b(-0.5, 0.5, 0.23, 0.31, 0.40, 0.84, TILE, "wall_tiles")
    p.b(-0.5, 0.5, -0.31, 0.23, 0.40, 0.50, TILE, "wall_tiles")
    p.b(-0.5, 0.5, -0.31, -0.19, 0.50, 1.00, TILE, "wall_tiles")
    for x in (-0.25, 0.25):
        p.tube((x, -0.19, 0.90), (x, -0.08, 0.90), 0.012, STEEL, sides=8)
        p.tube((x, -0.08, 0.905), (x, -0.08, 0.84), 0.012, STEEL, sides=8)
        p.b(x - 0.03, x + 0.03, -0.155, -0.140, 0.915, 0.935, STEEL, "metal")
    p.b(-0.5, 0.5, -0.305, -0.300, 1.22, 1.82, STEEL, "metal")
    p.quad((0.495, -0.299, 1.23), (-0.495, -0.299, 1.23), (-0.495, -0.299, 1.81), (0.495, -0.299, 1.81), (0.72, 0.75, 0.74), "mirror")
    p.b(-0.45, 0.45, -0.30, -0.20, 1.12, 1.13, (0.55, 0.57, 0.57), "gloss")


@piece(0.52, 0.52, 0.93)
def spinner(p):
    """脫水機: it wrings the washing and stands in every washroom."""
    p.pad(-0.25, 0.25, -0.25, 0.25, 0.04, 0.88, 0.035, ANY, "gloss", 1)
    p.pad(-0.255, 0.255, -0.255, 0.255, 0.86, 0.92, 0.02, (0.44, 0.50, 0.56), "gloss")
    p.round(0, 0.03, 0.92, 0.925, 0.17, (0.10, 0.13, 0.16), "gloss", sides=14)
    p.b(-0.20, 0.20, -0.22, -0.16, 0.92, 0.945, (0.55, 0.57, 0.58), "gloss")
    p.wire([(0.20, 0.25, 0.10), (0.21, 0.31, 0.05), (0.10, 0.36, 0.02), (-0.08, 0.37, 0.02)], 0.018, (0.42, 0.44, 0.45), "rubber", 6)


@piece(0.68, 0.72, 1.12)
def top_washer(p):
    """Filled from above; the box behind the lid takes the coins."""
    p.pad(-0.33, 0.33, -0.34, 0.33, 0.02, 0.93, 0.012, (0.60, 0.60, 0.58), "gloss")
    p.b(-0.26, 0.26, -0.12, 0.29, 0.93, 0.945, (0.62, 0.62, 0.60), "gloss")
    p.b(-0.20, 0.20, 0.29, 0.292, 0.932, 0.943, DARK, "rubber", sides="Y")
    p.slope(-0.33, 0.33, -0.20, 0.93, -0.26, 1.10, 0.015, (0.05, 0.055, 0.06), "gloss")
    p.b(-0.33, 0.33, -0.34, -0.25, 0.93, 1.10, (0.58, 0.58, 0.56), "gloss")
    p.b(0.12, 0.30, -0.32, -0.12, 1.10, 1.24, (0.50, 0.51, 0.52), "metal")
    p.b(0.20, 0.21, -0.12, -0.119, 1.15, 1.20, DARK, "rubber", sides="Y")
    for x in (-0.24, -0.16, -0.08):
        p.round(x, -0.225, 1.02, 1.03, 0.012, (0.45, 0.10, 0.08) if x < -0.2 else (0.60, 0.60, 0.58), "gloss", sides=6)


@piece(1.5, 0.34, 1.85)
def mailboxes(p):
    """A pigeon hole with a white plate for every room."""
    p.b(-0.75, 0.75, -0.17, 0.12, 0, 0.45, WALNUT, "timber")
    p.b(-0.75, 0.75, -0.17, -0.10, 0.45, 1.85, (0.02, 0.018, 0.016), "paint")
    for x in np.linspace(-0.75, 0.73, 11):
        p.b(x, x + 0.02, -0.17, 0.14, 0.45, 1.85, WALNUT, "timber")
    turn = np.random.default_rng(5)
    for k, z in enumerate(np.linspace(0.45, 1.83, 10)):
        p.b(-0.75, 0.75, -0.17, 0.13, z, z + 0.02, WALNUT, "timber")
        if k == 9:
            break
        for x in np.linspace(-0.75, 0.73, 11)[:-1]:
            p.quad((x + 0.138, 0.131, z - 0.012), (x + 0.032, 0.131, z - 0.012), (x + 0.032, 0.131, z + 0.022), (x + 0.138, 0.131, z + 0.022), (0.62, 0.62, 0.58), "gloss")
            if turn.random() < 0.35:
                p.b(x + 0.035, x + 0.125, -0.08, 0.10, z + 0.02, z + 0.02 + turn.uniform(0.008, 0.05), [(0.60, 0.58, 0.52), (0.36, 0.24, 0.13), (0.62, 0.62, 0.62)][int(turn.integers(3))], "paint")


@piece(0.92, 0.62, 1.25)
def booth(p):
    """A desk between boards, one of a row in the room where people study before examinations."""
    p.b(-0.46, 0.46, -0.31, 0.26, 0.71, 0.74, ASH, "timber")
    p.b(-0.46, 0.46, -0.31, -0.285, 0, 1.25, ASH, "timber")
    for x in (-0.46, 0.44):
        p.b(x, x + 0.02, -0.285, 0.24, 0, 1.25, ASH, "timber")
    p.b(-0.44, 0.44, -0.285, -0.08, 1.08, 1.10, ASH, "timber")
    p.b(-0.35, 0.35, -0.16, -0.12, 1.055, 1.08, (0.62, 0.61, 0.56), "lamp")


@piece(0.46, 0.34)
def microwave(p):
    p.pad(-0.23, 0.23, -0.17, 0.15, 0.01, 0.27, 0.008, (0.60, 0.60, 0.58), "gloss")
    p.b(-0.215, 0.10, 0.15, 0.162, 0.03, 0.25, (0.02, 0.021, 0.024), "gloss")
    p.b(0.07, 0.085, 0.162, 0.185, 0.05, 0.23, (0.55, 0.55, 0.53), "gloss")
    for z in (0.09, 0.18):
        p.tube((0.165, 0.15, z), (0.165, 0.172, z), 0.026, (0.50, 0.50, 0.48), "gloss", 10)


@piece(0.46, 0.32)
def toaster(p):
    """A small oven; its door is a pane."""
    p.pad(-0.23, 0.23, -0.16, 0.13, 0.015, 0.26, 0.008, (0.03, 0.03, 0.032), "metal")
    p.b(-0.21, 0.11, 0.13, 0.140, 0.035, 0.235, (0.09, 0.075, 0.06), "gloss")
    p.tube((-0.18, 0.155, 0.225), (0.08, 0.155, 0.225), 0.007, STEEL)
    for z in (0.06, 0.13, 0.20):
        p.tube((0.17, 0.13, z), (0.17, 0.152, z), 0.020, (0.30, 0.04, 0.03), "gloss", 10)


# ---------------------------------------------------------------- rooms

BLACK = (0.02, 0.02, 0.022)


@piece(0.50, 0.56)
def shell_chair(p):
    """The chair of the dormitories: a shell with a slot to carry it by, on black legs that spread."""
    _shell(p, ANY, 1, 0.22)
    p.b(-0.075, 0.075, -0.268, -0.236, 0.715, 0.742, DARK, "paint", sides="yY")
    for i in (-1, 1):
        p.wire([(i * 0.225, 0.25, 0), (i * 0.185, 0.02, 0.42), (i * 0.185, 0.17, 0.428)], 0.012, BLACK, "gloss", 6)
        p.wire([(i * 0.225, -0.27, 0), (i * 0.185, -0.02, 0.42), (i * 0.185, -0.15, 0.422)], 0.012, BLACK, "gloss", 6)
    p.tube((-0.185, 0.0, 0.415), (0.185, 0.0, 0.415), 0.010, BLACK, "gloss")


@piece(0.92, 0.62, 1.18)
def booth_wall(p):
    """One place in a row along the walls of an old 齋K: a shelf at the height of the eyes, slanted boards between neighbours."""
    p.b(-0.46, 0.46, -0.31, 0.24, 0.715, 0.745, CHERRY, "timber")
    p.b(-0.46, 0.46, -0.31, -0.03, 1.15, 1.17, CHERRY, "timber")
    p.b(-0.46, 0.46, -0.31, -0.295, 0.745, 1.15, (0.52, 0.47, 0.38), "paint", sides="Y")
    p.b(-0.46, 0.46, 0.215, 0.24, 0.66, 0.715, CHERRY, "timber", sides="xXyY")
    for x, s in ((-0.46, 1), (0.46, -1)):  # each of two neighbours has one face of the board
        q = [(x + 0.009 * s, -0.295, 0.745), (x + 0.009 * s, 0.17, 0.745), (x + 0.009 * s, -0.03, 1.15), (x + 0.009 * s, -0.295, 1.15)]
        p.quad(*(q if s > 0 else q[::-1]), CHERRY, "timber")
        a, b = sorted((x, x + 0.009 * s))
        p.quad((b, 0.17, 0.745), (a, 0.17, 0.745), (a, -0.03, 1.15), (b, -0.03, 1.15), CHERRY, "timber")
    p.tube((-0.42, 0.18, 0), (-0.42, 0.18, 0.715), 0.016, STEEL)
    p.b(-0.34, 0.34, -0.27, -0.23, 1.125, 1.15, (0.62, 0.61, 0.56), "lamp")


@piece(1.0, 1.1, 2.0)
def shower_grain(p):
    """Boards that look like wood, as the washrooms got them last."""
    _shower(p, "timber")


@piece(1.0, 1.1, 2.0)
def shower_grain_shut(p):
    _cell(p, 0.55, False, 0.5, "timber")


def _room_door(p, colour, louvre: bool) -> None:
    """The door of a bedroom, 1 m wide and high until its place stretches it: flat, a long handle, a lock above it, slats below in warm houses without cooling."""
    p.b(0, 1, -0.02, 0.02, 0, 1, colour, "gloss")
    dark = tuple(0.45 * c for c in colour)
    for s in (-1, 1):
        y = lambda d: s * (0.02 + d)
        slab = lambda x0, x1, d, z0, z1, c, m: p.b(x0, x1, *sorted((y(0), y(d))), z0, z1, c, m, sides="xX" + ("Y" if s > 0 else "y") + "zZ")
        if louvre:
            slab(0.14, 0.86, 0.002, 0.09, 0.40, dark, "paint")
            for z in np.linspace(0.10, 0.375, 11):
                p.quad(*[(x, y(d), h) for x, d, h in ((0.86, 0.018, z), (0.14, 0.018, z), (0.14, 0.003, z + 0.02), (0.86, 0.003, z + 0.02))][::s], colour, "gloss")
        slab(0.885, 0.925, 0.022, 0.41, 0.53, STEEL, "metal")
        slab(0.88, 0.93, 0.012, 0.555, 0.585, STEEL, "metal")


@piece(1.0, 0.06)
def leaf_cream(p):
    _room_door(p, (0.50, 0.44, 0.33), False)


@piece(1.0, 0.06)
def leaf_louvre(p):
    _room_door(p, (0.52, 0.47, 0.37), True)


@piece(1.0, 0.06)
def leaf_blue(p):
    _room_door(p, (0.20, 0.36, 0.52), True)


@piece(1.0, 0.06)
def leaf_cherry(p):
    _room_door(p, (0.17, 0.055, 0.035), False)


@piece(1.0, 0.03)
def transom(p):
    """The pane above the door of a bedroom, frosted; a wall is behind it. The place stretches it to the width of the door."""
    p.b(-0.5, 0.5, 0.0, 0.010, 0.0, 0.40, (0.46, 0.50, 0.48), "gloss", sides="Y")
    for x0, x1, z0, z1 in ((-0.53, 0.53, -0.03, 0.02), (-0.53, 0.53, 0.38, 0.43), (-0.53, -0.485, 0.02, 0.38), (0.485, 0.53, 0.02, 0.38), (-0.018, 0.018, 0.02, 0.38)):
        p.b(x0, x1, 0.0, 0.022, z0, z1, (0.44, 0.40, 0.31), "gloss", sides="xXYzZ")


@piece(0.16, 0.10)
def meter(p):
    """What the cooling of a room has used stands on it: it is paid by card. The pipe comes down from the ceiling. The wall is at -y."""
    p.pad(-0.065, 0.065, -0.05, 0.005, 1.42, 1.62, 0.012, (0.20, 0.205, 0.21), "gloss")
    p.quad((0.045, 0.007, 1.545), (-0.045, 0.007, 1.545), (-0.045, 0.007, 1.595), (0.045, 0.007, 1.595), (0.30, 0.36, 0.28), "gloss")
    p.quad((0.045, 0.007, 1.455), (-0.045, 0.007, 1.455), (-0.045, 0.007, 1.515), (0.045, 0.007, 1.515), (0.05, 0.17, 0.36), "paint")
    p.b(-0.04, 0.04, -0.05, -0.015, 1.27, 1.40, (0.52, 0.51, 0.47), "gloss")
    p.tube((0.0, -0.036, 1.62), (0.0, -0.036, 2.66), 0.012, (0.40, 0.40, 0.38), "metal", 6)


@piece(1.0, 0.3)
def old_pipes(p):
    """1 m of the pipes below the ceiling of an old corridor: painted grey more than once, two of them for wires."""
    for y, z, r, c in ((-0.10, -0.115, 0.042, (0.30, 0.295, 0.275)), (0.0, -0.10, 0.026, (0.40, 0.39, 0.36)), (0.065, -0.09, 0.013, (0.46, 0.45, 0.42)), (0.105, -0.09, 0.013, (0.20, 0.17, 0.145))):
        p.tube((-0.5, y, z), (0.5, y, z), r, c, "paint", 8)
    p.b(-0.012, 0.012, -0.15, 0.13, -0.17, -0.157, (0.22, 0.20, 0.18), "metal")
    for y in (-0.15, 0.125):
        p.b(-0.012, 0.012, y - 0.003, y + 0.003, -0.16, 0, (0.22, 0.20, 0.18), "metal")


def stalls(p) -> tuple:
    """The colour of the doors in the washrooms, where a house has one, or another on every storey."""
    own = p.style.get("stalls")
    return own[p.storey.level.index % len(own)] if own else (1, 1, 1)


def pantry(p) -> None:
    """公共廚房: sinks along the wall with an oven, a microwave and pots of steam, and a long table."""
    n = p.row("kitchen_unit", "far", 0.1, p.wide - 0.75, most=2, colour=p.style.get("fronts", (1, 1, 1)))
    if not n:
        p.row("kitchen_unit", "left", 0.4, most=2, colour=p.style.get("fronts", (1, 1, 1))) or p.row("kitchen_unit", "right", 0.4, most=2, colour=p.style.get("fronts", (1, 1, 1)))
    p.against(p.pick(["fridge", "fridge_b"]), "far", p.wide - 0.35)
    p.things = ("noodles", "snacks", "mug", "drink")
    for k in range(max(1, int((p.deep - 1.6) // 2.0))):
        x, y = (p.x0 + p.x1) / 2, p.y0 + 1.1 + 2.0 * k
        if p.put("table", x, y, 0, p.style["top"]):
            for sx in (-0.35, 0.35):
                for s in (-1, 1):
                    _chair(p, x + sx, y + s * 0.6, 90 + 90 * s, loose=True)
    p.spot("bins"), p.spot("water_box"), p.hang("ladles")


def _chair(p, x: float, y: float, look: float, **options) -> bool:
    kind, colour = p.style["chairs"][0] if "chairs" in p.style else ("chair", p.style["seat"])
    return p.put(kind, x, y, look, colour, **options)


def _cram_walls(p) -> bool:
    """One row of desks along three walls, also below the windows; tables in the middle where the room is wide."""
    placed = 0
    for side in ("far", "left", "right"):
        long = p.wide if side == "far" else p.deep - 0.66  # the corners belong to the far wall
        first = 0.05 if side == "far" else 1.15  # room for the door
        n = int((long - first - 0.05) // 0.92)
        for k in range(n):
            s = long - 0.05 - 0.92 * (k + 0.5) if side != "far" else p.wide / 2 + 0.92 * (k + 0.5 - n / 2)
            if not p.against("booth_wall", side, s):
                continue
            placed += 1
            if side == "far" and min(s, p.wide - s) < 1.0:
                continue  # nobody reaches the corner
            x, y, look = {"far": (p.x0 + s, p.y1 - 0.92, 0), "left": (p.x0 + 0.92, p.y0 + s, 270), "right": (p.x1 - 0.92, p.y0 + s, 90)}[side]
            _chair(p, x, y, look, gap=-0.05) if p.chance(0.92) else None
    if placed and p.wide > 5.2:
        for y in np.arange(p.y0 + 2.4, p.y1 - 2.2, 1.9):
            if p.put("table", (p.x0 + p.x1) / 2, y, 0, p.style["top"]):
                for s in (-1, 1):
                    _chair(p, (p.x0 + p.x1) / 2, y + s * 0.6, 90 + 90 * s, loose=True)
    return placed > 2


def cram(p) -> bool:
    """齋K: rows of desks between boards, back to back, with a way along one side, or along the walls."""
    if p.style.get("cram") == "walls":
        return _cram_walls(p)
    nx, ny = int((p.wide - 1.15) // 0.92), int((p.deep - 0.8) // 3.14)
    if nx < 2 or ny < 1:
        return False
    left = p.chance(0.5)
    for j in range(ny):
        y = p.y0 + 0.7 + (p.deep - 0.8) * (j + 0.5) / ny
        for i in range(nx):
            x = p.x0 + 1.05 + 0.92 * (i + 0.5) if left else p.x1 - 1.05 - 0.92 * (i + 0.5)
            for s in (-1, 1):
                if p.put("booth", x, y + s * 0.315, 0 if s > 0 else 180, gap=-0.01) and p.chance(0.9):
                    _chair(p, x, y + s * 0.98, 90 + 90 * s, gap=-0.05)
    p.row("bookcase", "door", 0.1, most=2)
    return True
