"""Homes of the teachers, each with a family of its own, and the halls where scooters stand."""

from __future__ import annotations

import zlib

import numpy as np

from . import places_dorms
from .pieces import DARK, STEEL, piece


# What a family has: in the living room along the walls, on its tables, on its walls, and beside the bed.
FAMILIES: list[tuple[tuple, tuple, tuple, tuple]] = [
    (("bookcase", "bookcase_b", "bookcase"), ("tea_set", "books", "orchid"), ("scroll", "scroll", "calendar"), ("bookcase", "desk")),  # books up to the ceiling
    (("shelf_cubes", "bookcase_b", "tent"), ("plush", "plush", "snacks"), ("small_picture", "small_picture", "calendar"), ("shelf_cubes", "plush")),  # small children
    (("piano", "music_stand", "bookcase"), ("papers", "record_player", "mug"), ("framed_poster", "small_picture"), ("guitar", "wardrobe")),  # music
    (("plant", "plant", "fish_shelf", "plant"), ("orchid", "cactus", "aquarium"), ("small_picture", "small_picture"), ("plant", "shelf_cubes")),  # a garden indoors
    (("bicycle", "rackets", "trophy_case"), ("bottle", "trophy"), ("framed_poster", "calendar"), ("yoga_mat", "wardrobe")),  # sport
    (("suitcase", "bookcase", "telescope"), ("globe", "camera", "papers"), ("framed_poster", "small_picture", "small_picture"), ("suitcase", "suitcase")),  # travels
    (("zither", "bookcase_c", "wing_chair"), ("tea_set", "go_board", "orchid"), ("scroll", "scroll", "scroll"), ("cabinet", "wing_chair")),  # tea and calligraphy
    (("carton", "carton", "carton", "chair_stack"), ("noodles", "carton"), (), ("carton", "carton")),  # they are moving in or out
    (("easel", "bookcase", "easel"), ("pens", "papers", "mug"), ("tall_picture", "small_picture", "picture"), ("easel", "shelf_cubes")),  # somebody paints
]


@piece(2.0, 0.1)
def bay_line(p):
    """Paint on the floor between two places."""
    p.b(-1.0, 1.0, -0.04, 0.04, 0.003, 0.004, (0.66, 0.66, 0.62), "paint", sides="Z")


@piece(0.9, 0.35)
def round_mirror(p):
    """A bulging mirror where one cannot see round the corner; hangs on a wall."""
    a = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    tip = lambda r, t, y: (r * np.cos(t), y - 0.12 * r * np.sin(t), 2.35 + r * np.sin(t))
    p.skin([[tip(r, t, y) for t in a[::-1]] for r, y in ((0.40, 0.02), (0.30, 0.055), (0.16, 0.08), (0.004, 0.088))], 0.0, (0.9, 0.9, 0.9), "mirror", closed=True)
    p.skin([[tip(r, t, y) for t in a[::-1]] for r, y in ((0.43, -0.04), (0.44, 0.03), (0.40, 0.03))], 0.0, (0.52, 0.15, 0.01), "gloss", closed=True)
    p.tube((0, -0.17, 2.35), (0, -0.02, 2.35), 0.025, STEEL, "metal", 8)


def _screen(p, shown: bool) -> None:
    """A wide screen on a low board, with what belongs to it."""
    p.pad(-0.95, 0.95, -0.21, 0.21, 0.05, 0.40, 0.008, (0.16, 0.10, 0.06), "timber")
    p.b(-0.9, 0.9, -0.18, 0.18, 0, 0.05, DARK, sides="xXyY")
    for x in (-0.32, 0.32):
        p.b(x - 0.004, x + 0.004, 0.21, 0.213, 0.08, 0.38, DARK, "rubber", sides="Y")
    p.b(-0.24, 0.24, -0.09, 0.09, 0.40, 0.412, DARK, "metal"), p.b(-0.04, 0.04, -0.05, -0.02, 0.41, 0.50, DARK, "metal", sides="xXyY")
    p.pad(-0.72, 0.72, -0.04, 0.01, 0.47, 1.29, 0.006, DARK, "gloss")
    if shown:
        p.front(-0.71, 0.71, 0.0108, 0.48, 1.28, "art", 7, how="screen")
    p.pad(0.50, 0.80, -0.10, 0.08, 0.40, 0.445, 0.01, (0.03, 0.03, 0.032), "gloss")  # the box of the cable company
    p.b(-0.78, -0.62, 0.02, 0.07, 0.40, 0.418, (0.04, 0.04, 0.045), "rubber")  # and what one never finds


@piece(1.9, 0.42, 0.42)
def home_screen(p):
    _screen(p, False)


@piece(1.9, 0.42, 0.42)
def home_screen_on(p):
    _screen(p, True)


def family(p) -> tuple:
    """One in a house, another one in every flat."""
    house, level = p.storey.house, p.storey.level
    flat = 0 if house.kind == "house" else level.index * 2 + level.rooms.index(p.room) // 5
    return FAMILIES[(zlib.crc32(house.key.encode()) + flat) % len(FAMILIES)]


def living(p) -> None:
    stand, p.things, p.walled, _ = family(p)
    side, other = ("left", "right") if p.chance(0.5) else ("right", "left")
    s = min(p.deep - 1.05, p.deep * 0.62)
    x = p.x0 + 1.55 if side == "left" else p.x1 - 1.55
    p.put("rug", x, p.y0 + s, 90, p.style["cloth"], loose=True) if p.wide > 3.4 else None
    p.against(p.pick(["sofa", "sofa", "ring_sofa"]) if p.wide > 5 else "sofa", side, s, p.style["cloth"]) or p.against("sofa", side, s, p.style["cloth"])
    p.put("low_table", x, p.y0 + s, 90) if p.wide > 3.4 else None
    p.put(p.pick(["armchair", "wing_chair", "leather_chair"]), x, p.y0 + s - 1.45, 0, p.style["cloth"])
    p.against(p.pick(["home_screen", "home_screen", "home_screen_on"]), other, s) or p.against("television", other, s)
    for kind in stand:
        p.spot(kind)
    if p.wide * p.deep > 28:  # a large one has a corner for reading or for homework too
        p.against("bookcase", side, 0.6), p.against("bookcase", side, 1.55), p.against("desk", other, 1.0, p.style["top"])
    p.put("plant", p.x1 - 0.3, p.y1 - 0.3), p.spot("shoes"), p.spot("umbrellas"), p.spot("standing_fan")
    for kind in p.walled:
        p.hang(kind)
    p.fixtures()


def dining(p) -> None:
    if p.storey.house.kind == "dormitory":
        return places_dorms.pantry(p)
    _, p.things, p.walled, _ = family(p)
    p.against("kitchen_unit", "far", 1.15) or p.against("kitchen_unit", "left", p.deep - 1.15)
    p.against(p.pick(["fridge", "fridge_b"]), "far", p.wide - 0.35)
    x, y = (p.x0 + p.x1) / 2, p.y0 + p.deep * 0.45
    if p.chance(0.4) and p.put("round_table", x, y, 0):
        for a in np.arange(4) * 90.0:
            p.put("chair", x + 0.78 * np.sin(np.radians(a)), y + 0.78 * np.cos(np.radians(a)), a + 180, (0.30, 0.19, 0.11), gap=-0.06)
    elif p.put("dining_table", x, y):
        for sx in (-0.3, 0.3):
            for s in (-1, 1):
                p.put("chair", x + sx, y + s * 0.62, 90 + 90 * s, (0.30, 0.19, 0.11), gap=-0.06)
    p.spot("electric_pot"), p.spot("water_box"), p.hang("ladles"), p.hang("calendar"), p.spot("bins")


def bedroom(p) -> None:
    from .furnish import SHEETS
    *_, p.walled, own = family(p)
    first, big = p.storey.level.rooms.index(p.room) % 2, p.wide > 2.9
    if big and not first:  # the parents
        p.against("double_bed", "far", p.wide * 0.5, p.pick(SHEETS)), p.against("bedside", "far", p.wide * 0.5 + 1.1), p.against("bedside", "far", p.wide * 0.5 - 1.1)
        p.row("wardrobe", p.pick(["left", "right"]), 0.9, most=2)
    else:  # a child, or somebody who studies
        p.against("bed", "far", 0.6, p.pick(SHEETS))
        if p.against("desk", "right", p.deep * 0.55, p.style["top"]):
            p.put("office_chair", p.x1 - 1.05, p.y0 + p.deep * 0.55, 90, p.style["cloth"], loose=True), p.put("desk_lamp", p.x1 - 0.3, p.y0 + p.deep * 0.55 + 0.45, 270, z=0.745, loose=True)
        p.row("wardrobe", "left", 0.9, most=1), p.spot("bookcase")
        p.things = p.pick([("books", "papers", "globe"), ("plush", "headphones"), ("laptop", "drink", "books")])
    for kind in own:
        p.spot(kind)
    for kind in p.walled[:2]:
        p.hang(kind)
    p.fixtures()


def parking(p) -> None:
    """Rows of scooters with painted places: full by the way in, emptier farther off, nobody quite straight."""
    paints = [(0.45, 0.45, 0.44), (0.05, 0.05, 0.055), (0.30, 0.05, 0.04), (0.06, 0.12, 0.28), (0.40, 0.30, 0.06), (0.16, 0.30, 0.32), (0.34, 0.36, 0.38), (0.45, 0.45, 0.44), (0.05, 0.05, 0.055), (0.30, 0.28, 0.24)]
    rows, long = max(1, int((p.deep - 1.4) // 4.2)), max(p.wide, p.deep)
    door = min((d for d, _ in p.doors), key=lambda d: d[1], default=np.array([p.x0, p.y0]))
    for r in range(rows):
        for s in (-1, 1):
            y, look = p.y0 + 1.6 + (p.deep - 1.8) * (r + 0.5) / rows + s * 1.0, 0 if s < 0 else 180
            wave, bikes = p.turn.uniform(0, 6.28), p.turn.uniform(p.x0, p.x1)
            for x in np.arange(p.x0 + 0.75, p.x1 - 0.6, 0.93):
                p.put("bay_line", x - 0.465, y, 90, loose=True)
                full = np.clip(1.12 - 1.1 * np.hypot(x - door[0], y - door[1]) / long + 0.22 * np.sin(x * 0.8 + wave), 0.12, 0.92)
                if not p.chance(full):
                    if p.chance(0.03):
                        p.put(p.pick(["helmet", "bottle"]), x, y + p.turn.uniform(-0.6, 0.6), p.turn.uniform(0, 360), p.pick(paints), loose=True)
                    continue
                askew = p.turn.normal(0, 3.5) if p.chance(0.85) else p.turn.uniform(-15, 15)
                at = (x + p.turn.uniform(-0.06, 0.06), y + s * p.turn.normal(0.02, 0.09), look + (180 if p.chance(0.06) else 0) + askew)
                if abs(x - bikes) < 2.6:
                    p.put("bicycle", *at, p.pick(paints))
                elif p.put("scooter", *at, p.pick(paints)) and p.items[-1][0][0] != "scooter_b" and p.chance(0.3):
                    p.put("helmet", at[0], at[1] + 0.42 * s, look, p.pick(paints), z=0.785, loose=True)
    p.hang("round_mirror"), p.hang("warning"), p.hang("warning"), p.spot("bins")


MAKE = {"living": living, "dining": dining, "bedroom": bedroom, "parking": parking}
