"""Two pictures for the road shader, both made from numbers: the wear of old asphalt, and what is painted on it.

wear repeats without a seam. Its channels: cracks, stains (smooth noise), grit (fine noise), tarred joints.
paint holds arrows, words and figures side by side, white on black, each as tall as a driver sees them stretched.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree

from ..config import ROOT
from ..materials import IMPORT

FOLDER = ROOT / "godot" / "assets" / "town"
SIDE = 1024
# Order in the picture of paint; road.gdshader counts along.
SYMBOLS = ("ahead", "left", "right", "ahead_left", "ahead_right", "slow", "stop", "scooter", "50", "40", "30", "bicycle", "tomare", "diamond", "bus", "school")
ACROSS, TALL, WIDE = 8, 512, 256


def _even(field: np.ndarray) -> np.ndarray:
    """Spread the values evenly between 0 and 1, so that a threshold in the shader is a share of the area."""
    order = np.empty(field.size)
    order[np.argsort(field, axis=None)] = np.linspace(0, 1, field.size)
    return order.reshape(field.shape)


def _cloudy(dice, steep: float, low: float = 0.0, high: float = 1e9) -> np.ndarray:
    """Noise that repeats: random waves, long ones stronger than short ones."""
    fx, fy = np.fft.fftfreq(SIDE) * SIDE, np.fft.rfftfreq(SIDE) * SIDE
    size = np.hypot(fx[:, None], fy[None])
    share = np.where((size > low) & (size < high), np.maximum(size, 1.0) ** -steep, 0.0)
    return np.fft.irfft2(np.fft.rfft2(dice.standard_normal((SIDE, SIDE))) * share, s=(SIDE, SIDE))


def _cells(dice, count: int, bend: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Distance in pixels to the borders between random cells."""
    spots = dice.random((count, 2)) * SIDE
    gx, gy = np.meshgrid(np.arange(SIDE), np.arange(SIDE), indexing="ij")
    at = np.column_stack([(gx + bend[0]).ravel(), (gy + bend[1]).ravel()]) % SIDE
    near, which = cKDTree(spots, boxsize=SIDE).query(at, 2, workers=4)
    apart = spots[which[:, 1]] - spots[which[:, 0]]
    apart -= np.round(apart / SIDE) * SIDE
    return ((near[:, 1] ** 2 - near[:, 0] ** 2) / 2 / np.maximum(np.hypot(*apart.T), 1e-6)).reshape(SIDE, SIDE)


def wear() -> np.ndarray:
    dice = np.random.default_rng(11)
    wide = lambda size, steep=1.9: _cloudy(dice, steep) / _cloudy(dice, steep).std() * size
    bend = wide(14), wide(14)
    fray = _cloudy(dice, 0.9, 20), _cloudy(dice, 0.9, 20)
    fray = tuple(f / f.std() * 2.2 for f in fray)
    bend = tuple(b + f for b, f in zip(bend, fray))
    area = _even(_cloudy(dice, 2.0))
    line = lambda distance, width: np.clip(1.2 - distance / width, 0, 1)
    # Long cracks far apart, and where the ground gives way a net of small ones.
    long = line(_cells(dice, 9, bend), 1.5 + 1.2 * area) * (_even(_cloudy(dice, 1.8)) > 0.3)
    middle = line(_cells(dice, 60, bend), 1.3) * np.clip((area - 0.55) / 0.12, 0, 1)
    net = line(_cells(dice, 900, tuple(b * 0.5 for b in bend)), 1.2) * np.clip((area - 0.80) / 0.08, 0, 1)
    cracks = np.maximum(np.maximum(long, middle), net * 0.9)
    stains = _even(_cloudy(dice, 1.55))
    grit = _even(_cloudy(dice, 0.75, 6))
    swing = wide(26, 2.4), wide(26, 2.4)
    tar = line(_cells(dice, 7, tuple(s + f * 0.4 for s, f in zip(swing, fray))), 4.2 + 2.0 * area) * (_even(_cloudy(dice, 2.0)) > 0.35)
    return (np.dstack([cracks, stains, grit, tar]) * 255 + 0.5).astype(np.uint8)


def paint() -> Image.Image:
    """Drawn twice as large, and made as narrow as they are on the road: words are three times as tall as they are wide."""
    sheet = Image.new("L", (ACROSS * WIDE, -(-len(SYMBOLS) // ACROSS) * TALL))
    for i, name in enumerate(SYMBOLS):
        cell = Image.new("L", (WIDE * 2, TALL * 2))
        _symbol(ImageDraw.Draw(cell), name)
        sheet.paste(cell.resize((WIDE, TALL), Image.LANCZOS), (i % ACROSS * WIDE, i // ACROSS * TALL))
    return sheet


def _symbol(pen: ImageDraw.ImageDraw, name: str) -> None:
    w, h = WIDE * 2, TALL * 2
    at = lambda points: [(w * x, h * y) for x, y in points]
    words = {"slow": "慢", "stop": "停", "50": "50", "40": "40", "30": "30", "scooter": "機車", "bus": "公車", "school": "學校", "tomare": "止まれ"}
    if name in words:
        text = words[name]
        latin = text.isdigit()
        font = next(p for p in (Path("C:/Windows/Fonts") / f for f in (("arialbd.ttf",) if latin else ("msjhbd.ttc", "meiryob.ttc", "msjh.ttc"))) if p.exists())
        rows = [text] if latin or len(text) == 1 else list(text)
        for k, row in enumerate(rows):
            face = ImageFont.truetype(str(font), 400)
            box = face.getbbox(row)
            ink = Image.new("L", (box[2] - box[0], box[3] - box[1]))
            ImageDraw.Draw(ink).text((-box[0], -box[1]), row, fill=255, font=face)
            tall = int(h * 0.92 / len(rows) - (0 if len(rows) == 1 else h * 0.02))
            ink = ink.resize((int(w * (0.86 if len(row) == 1 else 0.92)), tall), Image.LANCZOS)
            pen._image.paste(ink, (int((w - ink.size[0]) / 2), int(h * (0.04 + 0.94 * k / len(rows)))))
        return
    if name == "diamond":
        pen.line(at([(0.5, 0.05), (0.9, 0.5), (0.5, 0.95), (0.1, 0.5), (0.5, 0.05), (0.9, 0.5)]), fill=255, width=int(w * 0.10), joint="curve")
        return
    if name == "bicycle":
        for x in (0.24, 0.76):
            pen.ellipse([w * (x - 0.2), h * 0.52, w * (x + 0.2), h * 0.80], outline=255, width=int(w * 0.05))
        pen.line(at([(0.24, 0.66), (0.40, 0.42), (0.70, 0.42), (0.52, 0.66), (0.40, 0.42)]), fill=255, width=int(w * 0.05), joint="curve")
        pen.line(at([(0.76, 0.66), (0.68, 0.34), (0.82, 0.32)]), fill=255, width=int(w * 0.05), joint="curve")
        pen.line(at([(0.30, 0.36), (0.46, 0.36)]), fill=255, width=int(w * 0.06))
        return
    head = lambda tip, a, b: pen.polygon(at([tip, a, b]), fill=255)
    if name in ("ahead", "ahead_left", "ahead_right"):
        head((0.5, 0.02), (0.26, 0.38), (0.74, 0.38))
        pen.rectangle([w * 0.42, h * 0.36, w * 0.58, h * 0.98], fill=255)
    if name != "ahead":
        side = -1 if "left" in name else 1
        x = lambda v: 0.5 + side * v
        low, thick = (0.60, 0.07) if name.startswith("ahead") else (0.26, 0.10)
        if not name.startswith("ahead"):
            pen.rectangle([w * 0.42, h * low, w * 0.58, h * 0.98], fill=255)
        pen.polygon(at([(x(-0.08), low + 2.2 * thick), (x(-0.08), low), (x(0.26), low - 0.04), (x(0.26), low + thick - 0.02), (x(0.08), low + 1.3 * thick)]), fill=255)
        head((x(0.49), low + thick / 2 - 0.05), (x(0.22), low - 0.14), (x(0.22), low + thick + 0.07))


def make(folder: Path = FOLDER) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, picture in (("road_wear", Image.fromarray(wear(), "RGBA")), ("road_paint", paint())):
        picture.save(folder / f"{name}.png", optimize=True)
        (folder / f"{name}.png.import").write_text(IMPORT.format(name=f"town/{name}.png"), "utf-8")


if __name__ == "__main__":
    make()
