"""Raised letters for gates and signs, cut from an installed font."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from rasterio import features
from shapely.geometry import shape

from .mesh import Mesh

FONTS = Path("C:/Windows/Fonts")
NAMES = {"kai": "kaiu.ttf", "hei": "msjhbd.ttc", "ming": "mingliu.ttc", "latin": "arialbd.ttf", "serif": "timesbd.ttf"}
PIXELS = 160


@lru_cache(256)
def outlines(text: str, font: str = "hei", rough: float = 1.2) -> tuple:
    """Shapes of a line of text, one unit high, starting at x = 0, and its width. rough: by how many of 160 steps an edge may be off; with less every step stays a corner."""
    face = ImageFont.truetype(str(FONTS / NAMES.get(font, font)), PIXELS)
    left, top, right, bottom = face.getbbox(text)
    sheet = Image.new("L", (right - left + 8, bottom - top + 8))
    ImageDraw.Draw(sheet).text((4 - left, 4 - top), text, fill=255, font=face)
    ink = (np.asarray(sheet) > 127).astype(np.uint8)
    height = sheet.size[1]
    place = (1 / PIXELS, 0, -4 / PIXELS, 0, -1 / PIXELS, (height - 4) / PIXELS)
    parts = [shape(s).simplify(rough / PIXELS) for s, _ in features.shapes(ink, mask=ink > 0, connectivity=4, transform=place)]
    return tuple(p for p in parts if p.is_valid and p.area > 1e-5), (right - left) / PIXELS


def write(mesh: Mesh, text: str, foot, heading: float, size: float, depth: float = 0.05, surface: str = "painted_metal", colour=(0.8, 0.8, 0.8),
          font: str = "hei", align: str = "centre", vertical: bool = False, lean: float = 0.0, climb: bool = False) -> None:
    """Letters on an upright wall.

    foot is (x, y, z) of the lower edge at the alignment point, heading the compass direction the letters face,
    size the height of a letter in metres. vertical stacks the letters downwards from foot. lean tips them back, in degrees.
    climb turns the whole line on its side, so that it reads upwards.
    """
    from shapely import constrained_delaunay_triangles
    from shapely.geometry.polygon import orient

    if vertical:
        for i, letter in enumerate(text):
            write(mesh, letter, (foot[0], foot[1], foot[2] - i * size * 1.15), heading, size, depth, surface, colour, font, align, lean=lean)
        return
    parts, width = outlines(text, font, 1.2 if size > 0.8 else 3.0)
    start = {"left": 0.0, "centre": -width / 2, "right": -width}[align]
    a, tip = np.radians(heading), np.radians(lean)
    out = np.array([np.sin(a) * np.cos(tip), np.cos(a) * np.cos(tip), np.sin(tip)])
    right = np.array([-np.cos(a), np.sin(a), 0.0])  # as seen by somebody who reads the sign
    up = np.array([-np.sin(a) * np.sin(tip), -np.cos(a) * np.sin(tip), np.cos(tip)])
    if climb:
        right, up = up, -right
    base = np.asarray(foot, float)
    lift = lambda p, d: base + ((p[:, :1] + start) * right + p[:, 1:2] * up) * size + out * d
    for part in parts:
        part = orient(part)
        flat = np.concatenate([np.asarray(orient(t).exterior.coords)[:3, :2] for t in constrained_delaunay_triangles(part).geoms])
        mesh.add(lift(flat, depth), np.arange(len(flat)).reshape(-1, 3), surface, colour, solid=False)
        for ring in (part.exterior, *part.interiors):
            p = np.asarray(ring.coords)[:, :2]
            n = len(p) - 1
            i = np.arange(n)
            mesh.add(np.concatenate([lift(p, 0.0), lift(p, depth)]), np.concatenate([np.c_[i, i + 1, i + n + 2], np.c_[i, i + n + 2, i + n + 1]]), surface, colour, solid=False)
