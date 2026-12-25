"""A mown lawn of a warm country seen from above: broad blades of carpet grass, finer ones between, clover and other small weeds, dead blades below.

Photographs of lawns that may be used freely show fine northern grass from so high that no blade can be seen, which looks like felt near the feet.
Here every blade is laid down on its own, the lowest first, once as colour, once as height and once as the direction it faces.
"""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SIZE = 2.0  # metres
FINE = 2  # drawn this much larger
BLADES = 52000
GREENS = np.array([(0.050, 0.092, 0.020), (0.068, 0.112, 0.024), (0.040, 0.078, 0.022), (0.092, 0.128, 0.034)])
DEAD = np.array([(0.230, 0.175, 0.090), (0.160, 0.112, 0.055), (0.300, 0.240, 0.140), (0.095, 0.066, 0.036)])
CLOVER = np.array([(0.036, 0.082, 0.022), (0.050, 0.100, 0.026), (0.060, 0.112, 0.036)])
THATCH = np.array((0.050, 0.038, 0.022))
TALL = 0.060  # metres that the picture of the heights covers


def _field(rng: np.random.Generator, metres: float, n: int = 256) -> np.ndarray:
    """Evenly spread numbers in patches of about this size, without a seam."""
    rough = ndimage.gaussian_filter(rng.standard_normal((n, n)), metres / SIZE * n / 2.5, mode="wrap")
    return (np.argsort(np.argsort(rough, None)) / (n * n - 1)).reshape(n, n)


class _Plate:
    """Three pictures that are drawn at the same time. Lengths in metres, y downwards."""

    def __init__(self, side: int):
        self.scale = side / SIZE
        self.side = side
        self.sheets = [Image.new("RGB", (side, side), tuple(int(v) for v in self._ink(THATCH))), Image.new("L", (side, side), 4), Image.new("RGB", (side, side), (128, 128, 0))]
        self.pens = [ImageDraw.Draw(sheet) for sheet in self.sheets]

    @staticmethod
    def _ink(colour) -> np.ndarray:
        return np.clip(np.sqrt(np.clip(colour, 0, 1)) * 255 + 0.5, 0, 255)  # finer steps in the dark

    def face(self, ring: np.ndarray, colour: np.ndarray, height: float, lean: tuple[float, float], rough: float) -> None:
        """A flat piece. lean: sideways part of its normal, x to the right and y up in the picture."""
        inks = (tuple(int(v) for v in self._ink(colour)), int(np.clip(height / TALL, 0.02, 1) * 255), (int(np.clip(lean[0] * 0.5 + 0.5, 0, 1) * 255), int(np.clip(lean[1] * 0.5 + 0.5, 0, 1) * 255), int(rough * 255)))
        ring = ring * self.scale
        low, high = ring.min(0), ring.max(0)
        for sx in (0, -self.side, self.side):
            for sy in (0, -self.side, self.side):
                if low[0] + sx < self.side and high[0] + sx > 0 and low[1] + sy < self.side and high[1] + sy > 0:
                    points = [(x + sx, y + sy) for x, y in ring.tolist()]
                    for pen, ink in zip(self.pens, inks):
                        pen.polygon(points, fill=ink)


def _blade(plate: _Plate, x, y, way, bend, long, wide, start, peak, colour, joints=5) -> None:
    """Rises from its root to a peak and sinks again towards the tip, folded along the middle."""
    t = np.linspace(0, 1, joints + 1)
    turn = way + bend * t
    step = long / joints
    path = np.stack([x + np.concatenate([[0], np.cumsum(np.cos(turn[:-1]) * step)]), y + np.concatenate([[0], np.cumsum(np.sin(turn[:-1]) * step)])], 1)
    height = start + peak * np.sin(math.pi * np.minimum(t * 0.80 + 0.05, 1))
    half = wide / 2 * np.minimum(1, 0.6 + t) * (1 - np.clip((t - 0.55) / 0.45, 0, 1) ** 2.2)
    side = np.stack([-np.sin(turn), np.cos(turn)], 1)
    for i in range(joints):
        middle = float((height[i] + height[i + 1]) / 2)
        rise = float(height[i + 1] - height[i]) / step
        shade = 0.45 + 0.65 * min(1.0, middle / (0.55 * TALL))
        for sign in (-1, 1):
            ring = np.stack([path[i], path[i + 1], path[i + 1] + side[i + 1] * half[i + 1] * sign, path[i] + side[i] * half[i] * sign])
            lean = np.array((math.cos(turn[i]), math.sin(turn[i]))) * -rise - side[i] * sign * 0.38
            lean = lean / math.sqrt(1 + float(lean @ lean))
            plate.face(ring, colour * shade * (1 + 0.10 * sign), middle, (float(lean[0]), -float(lean[1])), 0.55)


def _trefoil(rng, plate: _Plate, x, y, size, height) -> None:
    turn, shade = rng.uniform(0, math.tau), 0.55 + 0.55 * min(1.0, height / (0.6 * TALL))
    colour = CLOVER[rng.integers(3)] * rng.uniform(0.8, 1.25) * shade
    tip = rng.normal(0, 0.25, 2)
    for k in range(3):
        a = turn + k * math.tau / 3
        out, side = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        for sign in (-1, 1):
            ring = np.array([(x, y) + out * size * u + side * size * v * sign for u, v in ((0.05, 0), (0.45, 0.42), (0.85, 0.46), (1.08, 0.24), (0.98, 0))])
            lean = tip - side * sign * 0.25
            plate.face(ring, colour * (1 + 0.08 * sign), height, (float(lean[0]), -float(lean[1])), 0.6)
            pale = np.array([(x, y) + out * size * u + side * size * v * sign for u, v in ((0.40, 0), (0.55, 0.30), (0.66, 0.30), (0.52, 0))])
            plate.face(pale, colour * 1.45, height, (float(lean[0]), -float(lean[1])), 0.6)


def _pennywort(rng, plate: _Plate, x, y, size, height) -> None:
    shade = 0.55 + 0.55 * min(1.0, height / (0.6 * TALL))
    colour, tip = np.array((0.060, 0.118, 0.026)) * rng.uniform(0.8, 1.25) * shade, rng.normal(0, 0.22, 2)
    a = rng.uniform(0, math.tau) + np.linspace(0.18, math.tau - 0.18, 15)
    ring = np.concatenate([[(x, y)], np.stack([x + np.cos(a) * size * (1 + 0.05 * np.cos(a * 7)), y + np.sin(a) * size * (1 + 0.05 * np.cos(a * 7))], 1)])
    plate.face(ring, colour, height, (float(tip[0]), -float(tip[1])), 0.5)
    for k in range(1, 15, 3):  # veins
        line = ring[k] - ring[0]
        side = np.array((-line[1], line[0])) * 0.035
        plate.face(np.stack([ring[0] - side, ring[0] + line * 0.85, ring[0] + side]), colour * 1.35, height, (float(tip[0]), -float(tip[1])), 0.5)


def draw(side: int = 2048, seed: int = 5, blades: int = BLADES) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Colour (linear), height 0 to 1, normal (0 to 1, y up in the picture) with roughness, and how open every place is to the sky."""
    rng = np.random.default_rng(seed)
    lush, dry, herbs, kind = _field(rng, 0.45), _field(rng, 0.30), _field(rng, 0.40), _field(rng, 0.50)
    pick = lambda field, x, y: field[int(y / SIZE * 256) % 256, int(x / SIZE * 256) % 256]
    todo = []
    for x, y in rng.uniform(0, SIZE, (blades, 2)):
        thick, brown, weedy = pick(lush, x, y), pick(dry, x, y), pick(herbs, x, y)
        if rng.random() > 0.86 + 0.25 * thick or weedy > 0.95 and rng.random() < 0.4:
            continue
        broad = pick(kind, x, y) + rng.normal(0, 0.15) > 0.30
        dead = rng.random() < 0.09 + 0.12 * max(0.0, brown - 0.55) / 0.45
        long = rng.uniform(0.035, 0.085) * (0.9 + 0.2 * thick) * (1.0 if broad else 0.9)
        wide = rng.uniform(0.0045, 0.0078) if broad else rng.uniform(0.0018, 0.0032)
        table = DEAD if dead else GREENS
        colour = (table[rng.integers(4)] * 0.6 + table[rng.integers(4)] * 0.4) * rng.uniform(0.75, 1.25)
        start, peak = (rng.uniform(0.0, 0.010), rng.uniform(0.002, 0.012)) if dead else (rng.uniform(0.002, 0.030) * (0.6 + 0.5 * thick), rng.uniform(0.006, 0.026))
        todo.append((start + peak * 0.7, _blade, (x, y, rng.uniform(0, math.tau), rng.normal(0, 0.45), long, wide, start, peak, colour)))
    for x, y in rng.uniform(0, SIZE, (int(blades * 0.6), 2)):  # what the mower left, trodden into the soil
        start = rng.uniform(0.0, 0.004)
        todo.append((start, _blade, (x, y, rng.uniform(0, math.tau), rng.normal(0, 0.6), rng.uniform(0.008, 0.035), rng.uniform(0.0012, 0.0040), start, 0.001, DEAD[rng.integers(4)] * rng.uniform(0.35, 1.3), 2)))
    for x, y in rng.uniform(0, SIZE, (int(blades * 0.55), 2)):
        weedy = pick(herbs, x, y)
        if weedy > 0.95 and rng.random() < 0.6 or rng.random() < 0.05:
            height = rng.uniform(0.012, 0.050)
            if pick(kind, x, y) > 0.5:
                todo.append((height, _trefoil, (rng, x, y, rng.uniform(0.005, 0.0095), height)))
            else:
                todo.append((height, _pennywort, (rng, x, y, rng.uniform(0.005, 0.011), height)))
    plate = _Plate(side * FINE)
    for _, tool, values in sorted(todo, key=lambda item: item[0]):
        if tool is _blade:
            tool(plate, *values)
        else:
            tool(values[0], plate, *values[1:])
    small = lambda sheet: np.asarray(sheet, np.float32).reshape(side, FINE, side, FINE, -1)
    colour = ((small(plate.sheets[0]) / 255) ** 2).mean((1, 3))
    height = small(plate.sheets[1]).mean((1, 3))[..., 0] / 255
    normal = small(plate.sheets[2]).mean((1, 3)) / 255
    # Between the blades it is dark: how far a place lies below what is around it.
    below = sum(np.clip(ndimage.gaussian_filter(height, metres * side / SIZE, mode="wrap") - height, 0, 1) for metres in (0.004, 0.012, 0.03))
    return colour, height, normal, np.clip(1 - below * 1.5, 0.15, 1)


def sheets(side: int = 2048) -> list[np.ndarray]:
    """The two pictures of a ground texture: neutral colour with height, and normal with openness and roughness."""
    from .materials import neutral
    from .colour import encode

    colour, height, normal, open_ = draw(side)
    # Bare places between the tufts lie as open as these: only what is lower than its neighbours counts as a gap.
    height = height - 0.8 * ndimage.gaussian_filter(height, 0.05 * side / SIZE, mode="wrap")
    low, high = np.percentile(height, [0.5, 99.5])
    colour = colour * (0.55 + 0.45 * open_[..., None])
    # Patches larger than a hand would show as the same spots every two metres; ground.gdshader spreads its own.
    wide = np.stack([ndimage.gaussian_filter(colour[..., k], 0.07 * side / SIZE, mode="wrap") for k in range(3)], 2)
    colour = colour * (wide.mean((0, 1)) / wide)
    colour = neutral(encode(np.clip(colour * 3, 0, 1)).astype(np.float32) / 255, 0.6)
    height = np.clip((height - low) / (high - low), 0.02, 1)
    return [np.dstack([colour, (height * 255).astype(np.uint8)]), (np.dstack([normal[..., :2], open_, normal[..., 2].clip(0.4, 1)]) * 255 + 0.5).astype(np.uint8)]
