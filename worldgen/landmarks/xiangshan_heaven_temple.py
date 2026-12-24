"""The Temple of the Jade Emperor in Hsinchu (Tiangongtan): halls with sweeping orange roofs around their courts.

The map gives every hall. Their heights are estimates, and the rich carving of the real temple is left out.
"""

from __future__ import annotations

import numpy as np

from ..lettering import write
from ..mesh import Mesh
from . import _coast as C

NAME = "新竹天公壇"
POSITION = (24.799546, 120.958611)
FLOODLIGHT = 0.45
SOURCES = [{**C.MAP, "url": "https://www.openstreetmap.org/way/341205717"}]
FRONT, MAIN, HALL, STAGE, GATE, OVEN = "三川殿", "靈霄寶殿(正殿)", "天公壇大禮堂", "戲台", "金闕門牌樓", "金爐"
TILES, RED, WALL, GOLD = (0.42, 0.13, 0.03), (0.30, 0.035, 0.025), (0.36, 0.17, 0.11), (0.45, 0.30, 0.06)
HEIGHTS = {FRONT: 8.0, MAIN: 12.0, HALL: 10.0, STAGE: 5.5, GATE: 6.5, OVEN: 5.0}


def _temple(features):
    found = [f for f in C.named(features, NAME, "amenity") if f["shape"] == "area"]
    return C.polygon(found[0]).buffer(12) if found else None


def amend(features) -> None:
    """Put the name of the temple before that of each hall: other temples have a front hall and a stage as well."""
    area = _temple(features)
    if area is None:
        return
    for f in features:
        name = f["tags"].get("name", "")
        if f["kind"] == "building" and f["shape"] == "area" and (f["type"] == "temple" or name in HEIGHTS) and not name.startswith(NAME) and area.contains(C.polygon(f)):
            f["tags"]["name"] = NAME + name


def replaces(feature: dict) -> bool:
    return feature["kind"] == "building" and feature["tags"].get("name", "").startswith(NAME)


def _roof(mesh: Mesh, at, half: float, deep: float, eaves: float, rise: float) -> None:
    """Two hollow slopes and a ridge that swings up at both ends. at(a, b, z) with a along the ridge."""
    s, t = np.linspace(-1, 1, 17), np.linspace(0, 1, 7)
    lift = lambda s: 0.16 * rise * np.abs(s) ** 3 * 2
    for side in (-1, 1):
        v = np.array([at(half * a, side * deep * b, eaves + rise * (1 - b) ** 1.45 + lift(a) * (0.6 + 0.4 * b)) for a in s for b in t])
        i, j = (g.ravel() for g in np.meshgrid(np.arange(len(s) - 1), np.arange(len(t) - 1), indexing="ij"))
        k, w = i * len(t) + j, len(t)
        faces = np.concatenate([np.c_[k, k + 1, k + w + 1], np.c_[k, k + w + 1, k + w]])
        mesh.add(v, faces, "roof_tiles", TILES)
        mesh.add(v - (0, 0, 0.12), faces[:, ::-1], "roof_tiles", TILES)
        for a, b in zip(s[:-1], s[1:]):
            mesh.beam(at(half * a, side * deep, eaves + lift(a) - 0.05), at(half * b, side * deep, eaves + lift(b) - 0.05), 0.14, 0.26, "wood", RED, solid=False)
    for a, b in zip(s[:-1], s[1:]):
        mesh.beam(at(half * a, 0, eaves + rise + lift(a) + 0.18), at(half * b, 0, eaves + rise + lift(b) + 0.18), 0.32, 0.5, "roof_tiles", TILES, solid=False)
    for end in (-1, 1):  # gables
        mesh.add([at(end * half * 0.94, -deep * 0.95, eaves - 0.1), at(end * half * 0.94, deep * 0.95, eaves - 0.1), at(end * half * 0.94, 0, eaves + rise * 0.93)], [[0, 1, 2], [0, 2, 1]], "plaster", WALL)


def _hall(mesh: Mesh, ground, shape, name: str, court) -> None:
    middle, u, n, length, width = C.axes(shape)
    if (court - middle) @ n < 0:
        n = -n
    height = HEIGHTS.get(name, 6.5)
    floor, low = C.floor_of(ground, shape)
    at = lambda a, b, z: (*(middle + u * a + n * b), z)
    turn = C.heading(u) - 90
    base = 0.36
    mesh.prism(shape.buffer(0.9, join_style="mitre").exterior.coords, low - 1, floor + base / 2, "stone", C.PALE)
    mesh.prism(shape.buffer(0.45, join_style="mitre").exterior.coords, low - 1, floor + base, "stone", C.PALE)
    z, half, deep = floor + base, length / 2, width / 2
    eaves = z + height * (0.42 if height > 9 else 0.62)
    # The hall is closed behind and at the sides and open towards the court, with a row of red columns in front.
    porch = min(3.0, width * 0.25)
    mesh.box(at(0, -porch / 2, z), (length - 0.6, width - porch, eaves - z), "plaster", WALL, heading=turn)
    face = deep - porch
    mesh.box(at(0, -porch / 2, z), (length - 0.5, width - porch + 0.1, 0.95), "stone", C.GREY, heading=turn)
    window = [(a, -deep, turn) for a in np.arange(-half + 2.4, half - 2.0, 4.0)] + [(s * (half - 0.3), d, turn + 90) for s in (-1, 1) for d in np.arange(-deep + 2.2, face - 1.6, 4.0)]
    for a, d, way in window:  # in the back and at both sides
        mesh.box(at(a, d, z + 1.45), (1.7, 0.16, 1.6), "stone", C.PALE, heading=way, solid=False)
        mesh.box(at(a, d, z + 1.6), (1.4, 0.22, 1.3), "wood", RED, heading=way, solid=False)
    for a in np.linspace(-half * 0.6, half * 0.6, 3 if length > 9 else 1) if length > 5 else (0.0,):
        mesh.box(at(a, face, z), (min(2.4, length * 0.2), 0.12, min(3.0, (eaves - z) * 0.75)), "wood", RED, heading=turn, solid=False)
    for a in np.linspace(-half + 0.5, half - 0.5, max(2, int(round(length / 4.2)) + 1)):
        mesh.lathe(at(a, deep - 0.45, z), [(0.34, 0), (0.34, 0.25), (0.23, 0.35), (0.22, eaves - z)], "wood", RED, segments=14)
    mesh.beam(at(-half, deep - 0.45, eaves - 0.35), at(half, deep - 0.45, eaves - 0.35), 0.3, 0.6, "wood", GOLD, solid=False)
    _roof(mesh, at, half + 1.1, deep + 1.3, eaves, min(3.2, width * 0.24))
    if height > 9:  # the great halls have a second storey with a roof of its own
        upper, top = eaves + min(3.2, width * 0.24) * 0.45, z + height * 0.8
        mesh.box(at(0, 0, upper), (length * 0.72, width * 0.56, top - upper), "plaster", WALL, heading=turn)
        mesh.box(at(0, width * 0.28, upper + 0.5), (length * 0.6, 0.12, max(0.6, top - upper - 1.0)), "wood", RED, heading=turn, solid=False)
        _roof(mesh, at, half * 0.72 + 1.1, width * 0.28 + 1.4, top, min(3.0, width * 0.2))
    if name in (FRONT, MAIN):
        text = "天公壇" if name == FRONT else "靈霄寶殿"
        mesh.box(at(0, deep - 0.2, eaves - 1.45), (4.4, 0.12, 1.15), "wood", (0.03, 0.03, 0.035), heading=turn, solid=False)
        write(mesh, text, (*at(0, deep - 0.12, 0)[:2], eaves - 1.25), C.heading(n), 0.8, 0.05, "gold", GOLD, font="kai")


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    area = _temple(features)
    if area is None:
        return mesh
    halls = [(f["tags"]["name"][len(NAME):], C.polygon(f)) for f in features if replaces(f) and f["shape"] == "area"]
    main = next((np.asarray(s.centroid.coords[0]) for name, s in halls if name == MAIN), np.asarray(area.centroid.coords[0]))
    front = next((np.asarray(s.centroid.coords[0]) for name, s in halls if name == FRONT), main)
    for name, shape in halls:
        if shape.area > 8:
            middle = np.asarray(shape.centroid.coords[0])
            # The main hall and the front hall look the same way, out of the temple. All others look at the court.
            court = middle + (front - main) if name in (MAIN, FRONT, HALL) else (front + main) / 2
            _hall(mesh, ground, shape, name, court)
    return mesh
