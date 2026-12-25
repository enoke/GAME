"""Pictures of what covers the ground: turf, seed heads, bamboo grass, rice, herbs, flowers, leaves of woodland plants, and dead leaves.

Every blade is painted on its own, from the back of the tuft to its front, with the shade it has there. Grass is painted
relative to the average colour of the ground (1 is as bright as the ground), so one picture fits every climate. What has
a colour of its own (herbs, flowers, leaves) is painted as it is.
"""

from __future__ import annotations

import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from .colour import encode, luminance, to_linear
from .materials import FOLDER

WIDE, HIGH = 1024, 512  # one picture; the plants stand on its lower edge
FINE = 3  # painted this much larger
RELATIVE = 4.0  # the brightest that a relative picture can hold

# Colour of living and dead parts, relative to the average of the ground.
FRESH = ((0.70, 1.00, 0.62), (0.95, 1.12, 0.70), (0.58, 0.86, 0.72), (1.15, 1.18, 0.70))
STRAW = ((2.9, 2.15, 2.0), (2.3, 1.65, 1.5), (3.3, 2.6, 2.6), (1.7, 1.1, 1.0))

IMPORT = """[remap]

importer="2d_array_texture"
type="CompressedTexture2DArray"

[deps]

source_file="res://assets/terrain/turf.png"

[params]

compress/mode=2
compress/high_quality=true
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
slices/horizontal=1
slices/vertical={count}
"""


class Sheet:
    """One picture that is being painted. Lengths are shares of its height, x runs from 0 to 2, y upwards from the ground."""

    def __init__(self, seed: int, relative: bool):
        self.dice = np.random.default_rng(seed)
        self.relative = relative
        self.size = HIGH * FINE
        self.image = Image.new("RGBA", (WIDE * FINE, HIGH * FINE))
        self.pen = ImageDraw.Draw(self.image)

    def ink(self, colour, light: float) -> tuple[int, int, int, int]:
        value = encode(np.clip(np.asarray(colour) * light / (RELATIVE if self.relative else 1.0), 0, 1))
        return int(value[0]), int(value[1]), int(value[2]), 255

    def at(self, x: float, y: float) -> tuple[float, float]:
        return x * self.size, (1.0 - y) * self.size

    def blade(self, x, y, angle, long, wide, bend, colour, light, *, steps=9, fold=0.16, low=0.35, top=0.5, shape=0.55, rib=None):
        """A leaf from (x, y). angle: from upright, in radians. bend: how far it turns until its tip. shape: where it is widest."""
        path, turn = [(x, y)], angle
        for i in range(steps):
            turn = angle + bend * ((i + 0.5) / steps) ** 1.4
            path.append((path[-1][0] + math.sin(turn) * long / steps, path[-1][1] + math.cos(turn) * long / steps))
        rim = []
        for i, (px, py) in enumerate(path):
            t = i / steps
            half = wide / 2 * (min(1.0, 0.55 + 0.45 * t / shape) if t < shape else (1 - ((t - shape) / (1 - shape)) ** 1.6))
            ahead, back = path[min(i + 1, steps)], path[max(i - 1, 0)]
            dx, dy = ahead[0] - back[0], ahead[1] - back[1]
            size = math.hypot(dx, dy) or 1.0
            rim.append((-dy / size * half, dx / size * half))
        for i in range(steps):
            t = (i + 0.5) / steps
            shade = light * (low + (1 - low) * min(1.0, max(path[i][1], 0.0) / max(top, 1e-3)) ** 0.8)
            (ax, ay), (bx, by), (aw, ah), (bw, bh) = path[i], path[i + 1], rim[i], rim[i + 1]
            for sign, gain in ((1, 1 + fold), (-1, 1 - fold)):
                self.pen.polygon([self.at(ax, ay), self.at(bx, by), self.at(bx + bw * sign, by + bh * sign), self.at(ax + aw * sign, ay + ah * sign)], fill=self.ink(colour, shade * gain))
            if rib is not None and t < 0.85:
                self.pen.line([self.at(ax, ay), self.at(bx, by)], fill=self.ink(rib, shade), width=max(1, round(wide * self.size * 0.14)))
        return path

    def dot(self, x, y, wide, high, colour, light, angle=0.0):
        """A small leaf, petal or seed."""
        c, s = math.cos(angle), math.sin(angle)
        ring = []
        for k in range(10):
            u, v = math.cos(k * math.tau / 10) * wide / 2, math.sin(k * math.tau / 10) * high / 2
            ring.append(self.at(x + u * c + v * s, y - u * s + v * c))
        self.pen.polygon(ring, fill=self.ink(colour, light))

    def pick(self, colours, dry: float = 0.0):
        dice = self.dice
        table = STRAW if dice.random() < dry else colours
        a, b = np.array(table[dice.integers(len(table))]), np.array(table[dice.integers(len(table))])
        return (a + (b - a) * dice.random()) * dice.uniform(0.82, 1.2)

    def finish(self, level: float | None) -> np.ndarray:
        """Shrink the picture and let the colours run out into the empty parts, where the mipmaps would otherwise turn dark."""
        data = np.asarray(self.image, np.float32) / 255
        cover = data[..., 3]
        light = to_linear(data[..., :3]) * cover[..., None]
        small = lambda f: f.reshape(HIGH, FINE, WIDE, FINE, -1).mean((1, 3))
        alpha, light = small(cover[..., None])[..., 0], small(light)
        colour = light / np.maximum(alpha, 1e-4)[..., None]
        if level is not None:  # the average of the whole tuft
            colour *= level * (1.0 if not self.relative else 1.0 / RELATIVE) / max(float(luminance((colour * alpha[..., None]).sum((0, 1)) / alpha.sum())), 1e-4)
        gaps = alpha < 0.02
        row, col = ndimage.distance_transform_edt(gaps, return_distances=False, return_indices=True)
        colour = colour[row, col]
        soft = np.stack([ndimage.gaussian_filter(colour[..., c], 6) for c in range(3)], 2)
        colour = np.where(gaps[..., None], soft, colour)
        return np.dstack([encode(np.clip(colour, 0, 1)), (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)])


def _spread(dice, count: int) -> np.ndarray:
    """Even but irregular places across a picture, with room at its sides, in clumps."""
    x = (np.arange(count) + dice.uniform(0, 1, count)) / count
    return 0.10 + 1.80 * (x + 0.02 * np.sin(x * 31 + dice.uniform(0, 6)))


def _clump(x: float, seed: float) -> float:
    """How tall the turf grows at this place of the picture, 0.6 to 1."""
    return 0.80 + 0.13 * math.sin(x * 5.3 + seed) + 0.07 * math.sin(x * 13.7 + seed * 2.1)


def _sward(sheet: Sheet, blades: int, tall: float, wide: float, dry: float, spread: float, bend: float, seed: float) -> None:
    """Dense blades in rows from the back to the front, with dead ones between and lying below them."""
    dice = sheet.dice
    for row in range(7):
        depth = row / 6
        for x in _spread(dice, blades // 7):
            side = min(1.0, x / 0.25, (2.0 - x) / 0.25)  # lower towards the sides, or the edge of the picture shows
            high = tall * _clump(x, seed) * dice.uniform(0.55, 1.05) * (1.05 - 0.45 * depth) * (0.45 + 0.55 * side)
            dead = dry * (1.5 - depth)
            light = (0.50 + 0.55 * depth) * dice.uniform(0.72, 1.28)
            lean = dice.normal(0, spread)
            sheet.blade(x, -0.02, lean, high * dice.uniform(1.0, 1.25), wide * dice.uniform(0.7, 1.3), lean * 0.8 + dice.normal(0, bend), sheet.pick(FRESH, dead), light, top=tall * 0.9)
    for x in _spread(dice, blades // 9):  # dead matter
        angle = dice.choice((-1, 1)) * dice.uniform(1.1, 1.6)
        sheet.blade(x, dice.uniform(0.0, 0.05), angle, dice.uniform(0.1, 0.3), wide * 0.8, dice.normal(0, 0.4), sheet.pick(STRAW), dice.uniform(0.25, 0.5), top=0.12)


def _panicle(sheet: Sheet, x, y, angle, long, colour, light, loose: float) -> None:
    """A seed head: dense like timothy grass, or loose like meadow grass."""
    dice = sheet.dice
    for t in np.linspace(0, 1, int(60 * long / 0.16)):
        px, py = x + math.sin(angle) * long * t, y + math.cos(angle) * long * t
        away = loose * long * 0.42 * (1 - t) ** 0.8 * math.sin(math.pi * min(1.0, 0.25 + t)) + 0.004
        for k in range(3):
            off = dice.uniform(-1, 1) * away
            sheet.dot(px + off, py + abs(off) * 0.5, 0.0055, 0.014, colour * dice.uniform(0.7, 1.3), light, angle + off * 8)
        if loose > 0.3 and dice.random() < 0.3:
            off = dice.uniform(-1, 1) * away
            sheet.pen.line([sheet.at(px, py), sheet.at(px + off, py + abs(off) * 0.5)], fill=sheet.ink(colour, light * 0.8), width=1)


def _stems(sheet: Sheet, count: int, low: float, high: float) -> None:
    dice = sheet.dice
    for x in _spread(dice, count):
        tall = dice.uniform(low, high)
        lean = dice.normal(0, 0.12)
        colour = np.array(((1.9, 1.75, 1.3), (2.6, 2.1, 1.9), (1.5, 1.7, 1.0))[dice.integers(3)])
        light = dice.uniform(0.75, 1.1)
        path = sheet.blade(x, 0.0, lean, tall, 0.0052, lean * 1.5, colour, light, shape=0.9, fold=0.1, top=0.5)
        turn = lean * 2.2
        head = np.array(((2.2, 1.55, 1.75), (3.0, 2.35, 2.2), (2.4, 2.0, 1.5), (1.7, 1.2, 1.5))[dice.integers(4)])
        _panicle(sheet, path[-2][0], path[-2][1], turn, dice.uniform(0.09, 0.19), head, light * 1.05, float(dice.choice((0.1, 0.5, 0.9))))
        if dice.random() < 0.6:  # the leaf on the stem
            place = path[len(path) // 2]
            sheet.blade(place[0], place[1], lean + dice.choice((-1, 1)) * 0.6, dice.uniform(0.08, 0.18), 0.008, dice.normal(0, 0.8), sheet.pick(FRESH, 0.3), light, top=0.4)


def turf(seed: int) -> np.ndarray:
    sheet = Sheet(seed, True)
    _sward(sheet, 620, 0.92, 0.0165, 0.16, 0.24, 0.45, seed)
    return sheet.finish(1.0)


def meadow(seed: int) -> np.ndarray:
    sheet = Sheet(seed, True)
    _stems(sheet, 11, 0.55, 0.78)
    _sward(sheet, 640, 0.60, 0.0120, 0.24, 0.28, 0.65, seed)
    _stems(sheet, 5, 0.45, 0.72)
    return sheet.finish(1.08)


def stems(seed: int) -> np.ndarray:
    sheet = Sheet(seed, True)
    _stems(sheet, 24, 0.45, 0.80)
    return sheet.finish(1.75)


def tussock(seed: int) -> np.ndarray:
    """Sedge and other grasses that stand in bunches: two of them, arching from their middle, with dead leaves below."""
    sheet = Sheet(seed, True)
    dice = sheet.dice
    for middle in (0.55, 1.45):
        for i in range(330):
            depth = i / 329
            lean = dice.normal(0, 0.62) * (1.15 - 0.35 * depth)
            dead = 0.75 if i < 90 else 0.20
            long = dice.uniform(0.45, 0.98) * (1 - 0.25 * depth)
            sheet.blade(middle + dice.normal(0, 0.06), -0.02, lean * 0.55, long, dice.uniform(0.008, 0.014), lean * 1.5 + np.sign(lean) * dice.uniform(0.1, 0.8), sheet.pick(FRESH, dead), (0.5 + 0.55 * depth) * dice.uniform(0.7, 1.3), top=0.6, steps=11)
    return sheet.finish(1.0)


def bamboo(seed: int) -> np.ndarray:
    """Yushan cane: thin stems, and at every joint a fan of short pointed leaves with pale, dry edges."""
    sheet = Sheet(seed, True)
    dice = sheet.dice
    green = ((0.80, 1.05, 0.55), (1.05, 1.16, 0.62), (1.35, 1.30, 0.80), (0.62, 0.88, 0.55))
    for row in range(8):
        depth = row / 7
        for x in _spread(dice, 20):
            side = min(1.0, x / 0.25, (2.0 - x) / 0.25)
            tall = (0.98 - 0.42 * depth) * dice.uniform(0.78, 1.0) * (0.5 + 0.5 * side)
            lean = dice.normal(0, 0.10)
            light = (0.42 + 0.62 * depth) * dice.uniform(0.8, 1.2)
            path = sheet.blade(x, -0.02, lean, tall * 0.92, 0.008, lean * 1.5, np.array((1.5, 1.35, 0.8)), light * 0.8, shape=0.9, steps=8, top=0.8, low=0.2)
            for joint in range(2, 9):
                px, py = path[joint]
                for k in range(3 if joint < 8 else 5):
                    way = dice.choice((-1, 1)) * dice.uniform(0.35, 1.25) if joint < 8 else dice.normal(0, 0.55)
                    leaf = sheet.pick(green, 0.10)
                    sheet.blade(px, py, lean + way, dice.uniform(0.10, 0.17), dice.uniform(0.018, 0.026), way * dice.uniform(0.2, 0.8), leaf, light * dice.uniform(0.75, 1.3), steps=5, shape=0.3, top=0.8, low=0.25, fold=0.2)
    return sheet.finish(1.0)


def rice(seed: int) -> np.ndarray:
    """Three hills of rice in a row, with drooping ears."""
    sheet = Sheet(seed, True)
    dice = sheet.dice
    for middle in (0.36, 1.0, 1.64):
        for i in range(120):
            depth = i / 119
            lean = dice.normal(0, 0.20)
            sheet.blade(middle + dice.normal(0, 0.05), -0.02, lean, dice.uniform(0.55, 1.0) * (1 - 0.15 * depth), dice.uniform(0.010, 0.017), lean * 1.4 + dice.normal(0, 0.35), sheet.pick(FRESH, 0.10), (0.5 + 0.55 * depth) * dice.uniform(0.75, 1.25), top=0.8, low=0.25)
        for i in range(9):
            lean = dice.normal(0, 0.16)
            path = sheet.blade(middle + dice.normal(0, 0.05), 0.0, lean, dice.uniform(0.62, 0.80), 0.006, lean * 2, np.array((1.6, 1.7, 0.9)), 1.0, top=0.6)
            way, (px, py) = float(np.sign(lean) or 1), path[-1]
            for t in np.linspace(0, 1, 46):  # the ear hangs over
                turn = lean * 2 + way * (0.3 + 1.9 * t)
                px, py = px + math.sin(turn) * 0.0045, py + math.cos(turn) * 0.0045
                sheet.dot(px + dice.normal(0, 0.006), py + dice.normal(0, 0.005), 0.008, 0.017, np.array((2.6, 2.1, 1.0)) * dice.uniform(0.8, 1.2), 1.0, turn)
    return sheet.finish(1.0)


def _half(sheet: Sheet, side: int):
    """Two square pictures share one layer: x from the middle of the left or the right one."""
    return lambda x: 0.5 + side + x


def silvergrass(seed: int) -> np.ndarray:
    """Miscanthus: long arching leaves with a white rib; to the right with plumes."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    greens = ((0.060, 0.092, 0.034), (0.080, 0.108, 0.040), (0.046, 0.075, 0.030))
    dry = ((0.23, 0.18, 0.10), (0.15, 0.12, 0.07))
    for side in (0, 1):
        place = _half(sheet, side)
        if side:
            for i in range(17):
                lean = dice.normal(0.03, 0.17)
                tall = dice.uniform(0.54, 0.80) * (1 - 0.4 * abs(lean))
                path = sheet.blade(place(dice.normal(0, 0.04)), 0, lean, tall, 0.006, lean * 1.2, np.array((0.20, 0.18, 0.09)), 0.9)
                pale = np.array(((0.44, 0.38, 0.28), (0.36, 0.26, 0.18), (0.50, 0.46, 0.37), (0.30, 0.23, 0.14))[dice.integers(4)])
                (px, py), turn = path[-1], lean * 2
                nod = dice.uniform(0.2, 0.9)  # the wind has laid all plumes to the same side
                long = dice.uniform(0.75, 1.15)
                for joint in range(16):  # a feather: thin threads from a stalk that hangs over, long below and short at the tip
                    turn += nod / 16
                    px, py = px + math.sin(turn) * 0.0085 * long, py + math.cos(turn) * 0.0085 * long
                    for way in (-1, 1):
                        bend = turn + way * dice.uniform(0.10, 0.42)
                        qx, qy, light = px, py, dice.uniform(0.55, 1.15) * (0.8 if way < 0 else 1.0)
                        for t in range(int(15 * long * (1 - 0.5 * joint / 15))):
                            bend += 0.035 * nod + 0.012
                            qx, qy = qx + math.sin(bend) * 0.0062, qy + math.cos(bend) * 0.0062
                            if qy < 0.99:
                                sheet.dot(qx, qy, 0.0026, 0.008, pale * light * (0.75 + 0.035 * t), 1.0, bend + dice.normal(0, 0.4))
        for i in range(125):
            depth = i / 124
            lean = dice.normal(0, 0.42) * (1.1 - 0.3 * depth)
            colour = np.array((dry if dice.random() < (0.55 if i < 30 else 0.07) else greens)[dice.integers(2)]) * dice.uniform(0.75, 1.3)
            reach = min(0.95, 0.46 / max(abs(math.sin(lean * 1.6)), 0.3))
            sheet.blade(place(dice.normal(0, 0.035)), -0.02, lean * 0.6, dice.uniform(0.6, 1.0) * reach, dice.uniform(0.012, 0.019), lean * 1.2 + np.sign(lean) * dice.uniform(0.2, 0.9), colour, (0.5 + 0.55 * depth), steps=12, top=0.6, shape=0.35,
                        rib=(0.15, 0.17, 0.09) if i > 60 else None)
    return sheet.finish(None)


def _leafy(sheet: Sheet, place, count: int, tall: float, wide: float, greens, leaf: float) -> list[tuple[float, float]]:
    """Low herbs with branching stems and small leaves. Returns where the shoots end."""
    dice, tips = sheet.dice, []
    for i in range(count):
        depth = i / max(count - 1, 1)
        lean = dice.normal(0, 0.45)
        light = (0.5 + 0.6 * depth) * dice.uniform(0.8, 1.2)
        path = sheet.blade(place(dice.normal(0, wide)), 0, lean * 0.6, tall * dice.uniform(0.5, 1.0) * (1 - 0.35 * depth), 0.007, lean * 0.6, np.array((0.07, 0.085, 0.035)), light, shape=0.9, steps=8, top=tall)
        for j in range(1, 9):
            for way in (-1, 1):
                colour = np.array(greens[dice.integers(len(greens))]) * dice.uniform(0.75, 1.3)
                sheet.blade(*path[j], lean * 0.8 + way * dice.uniform(0.7, 1.5), leaf * dice.uniform(0.6, 1.15), leaf * dice.uniform(0.38, 0.55), way * dice.uniform(-0.1, 0.7), colour, light * dice.uniform(0.8, 1.2), steps=5, shape=0.38, fold=0.14, top=tall, low=0.35)
        tips.append(path[-1])
    return tips


def _daisy(sheet: Sheet, x, y, size, petals: int, colour, heart, flat: float) -> None:
    dice, turn = sheet.dice, sheet.dice.uniform(0, 1)
    for k in range(petals):
        a = turn + k * math.tau / petals
        sheet.dot(x + math.cos(a) * size * 0.30, y + math.sin(a) * size * 0.30 * flat, size * 0.42, size * 0.36 * max(flat, 0.5), np.array(colour) * dice.uniform(0.75, 1.05), 1.0, -a)
    sheet.dot(x, y, size * 0.30, size * 0.30 * flat, heart, 1.0)


GREENS = ((0.050, 0.085, 0.026), (0.070, 0.105, 0.030), (0.040, 0.068, 0.026))


def weeds(seed: int) -> np.ndarray:
    """Beggarticks, the white flower of every wayside in Taiwan; to the right the same without flowers."""
    sheet = Sheet(seed, False)
    for side in (0, 1):
        tips = _leafy(sheet, _half(sheet, side), 15, 0.84, 0.13, GREENS, 0.115)
        if side == 0:
            for x, y in tips:
                if sheet.dice.random() < 0.8:
                    _daisy(sheet, x, y + 0.02, 0.060, 6, (0.72, 0.72, 0.68), (0.55, 0.36, 0.03), sheet.dice.uniform(0.45, 0.9))
    return sheet.finish(None)


def flowers(seed: int) -> np.ndarray:
    """Buttercups and dandelions on thin stems; to the right clover and daisies."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    place = _half(sheet, 0)
    _leafy(sheet, place, 16, 0.34, 0.20, GREENS, 0.10)
    for i in range(17):
        lean = dice.normal(0, 0.30)
        path = sheet.blade(place(dice.normal(0, 0.15)), 0, lean, dice.uniform(0.45, 0.85), 0.006, lean * 0.3, np.array((0.08, 0.10, 0.04)), 0.9, shape=0.9)
        _daisy(sheet, *path[-1], dice.uniform(0.045, 0.065), 5 if i % 3 else 12, (0.74, 0.50, 0.015), (0.55, 0.33, 0.01), dice.uniform(0.4, 0.9))
    place = _half(sheet, 1)
    for i in range(60):  # clover: three leaves on a stalk
        x, y = place(dice.normal(0, 0.17)), dice.uniform(0.05, 0.42)
        light = 0.55 + 0.5 * i / 59
        sheet.pen.line([sheet.at(x, 0), sheet.at(x, y)], fill=sheet.ink((0.05, 0.07, 0.03), light), width=4)
        for way in (-1.2, 0, 1.2):
            sheet.dot(x + math.sin(way) * 0.026, y + math.cos(way) * 0.016, 0.046, 0.036, np.array(GREENS[dice.integers(3)]) * dice.uniform(0.8, 1.3), light, way)
    for i in range(15):
        lean = dice.normal(0, 0.25)
        path = sheet.blade(place(dice.normal(0, 0.15)), 0, lean, dice.uniform(0.40, 0.72), 0.006, lean * 0.3, np.array((0.08, 0.10, 0.04)), 0.9, shape=0.9)
        if i % 2:
            _daisy(sheet, *path[-1], 0.060, 13, (0.75, 0.75, 0.72), (0.60, 0.40, 0.02), dice.uniform(0.4, 0.9))
        else:
            for k in range(46):  # a ball of clover flowers
                a, r = dice.uniform(0, math.tau), math.sqrt(dice.random()) * 0.024
                sheet.dot(path[-1][0] + math.cos(a) * r, path[-1][1] + math.sin(a) * r, 0.007, 0.013, np.array((0.62, 0.50, 0.50)) * dice.uniform(0.7, 1.1), 1.0, a)
    return sheet.finish(None)


def lupins(seed: int) -> np.ndarray:
    """Nootka lupin, which turns Icelandic slopes blue in June; to the right with pods after flowering."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    for side in (0, 1):
        place = _half(sheet, side)
        for i in range(64):  # leaves like hands
            x, y = place(dice.normal(0, 0.17)), dice.uniform(0.05, 0.55)
            light = 0.5 + 0.6 * i / 63
            sheet.blade(place(dice.normal(0, 0.10)), 0, dice.normal(0, 0.3), y, 0.006, 0.0, np.array((0.06, 0.08, 0.035)), light * 0.8)
            for k in range(8):
                a = -1.9 + 3.8 * k / 7
                sheet.blade(x, y, a, dice.uniform(0.06, 0.095), 0.020, a * 0.2, np.array(((0.045, 0.085, 0.045), (0.062, 0.105, 0.050))[k % 2]) * dice.uniform(0.8, 1.25), light, steps=4, shape=0.6, top=0.5)
        for i in range(10):
            lean, tall = dice.normal(0, 0.16), dice.uniform(0.62, 0.95)
            path = sheet.blade(place(dice.normal(0, 0.12)), 0, lean, tall, 0.008, 0.0, np.array((0.09, 0.09, 0.06)), 0.9, shape=0.95)
            for t in np.linspace(0, 1, 34):
                y = tall * (0.52 + 0.48 * t)
                x = path[0][0] + math.sin(lean) * y
                for k in range(4 if side == 0 else 1):
                    off = dice.uniform(-1, 1) * 0.030 * (1.05 - t) + dice.normal(0, 0.002)
                    colour = np.array((0.060, 0.050, 0.23)) if dice.random() < 0.82 else np.array((0.21, 0.19, 0.38))
                    sheet.dot(x + off, y * math.cos(lean), 0.020 * (1.1 - 0.6 * t), 0.017, (colour if side == 0 else np.array((0.10, 0.10, 0.055))) * dice.uniform(0.75, 1.3), 1.0, off * 20)
    return sheet.finish(None)


def heath(seed: int) -> np.ndarray:
    """Crowberry and heather, low cushions of tiny leaves; to the right a cushion of moss with grass in it."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    for side in (0, 1):
        place = _half(sheet, side)
        for i in range(210 if side == 0 else 520):
            depth = i / (209 if side == 0 else 519)
            x = dice.uniform(-0.44, 0.44)
            edge = math.sqrt(max(0.0, 1 - (x / 0.46) ** 2))
            if side == 0:
                lean, light = dice.normal(x * 0.9, 0.3), (0.42 + 0.7 * depth) * dice.uniform(0.8, 1.2)
                path = sheet.blade(place(x), 0, lean, edge * dice.uniform(0.35, 0.62) * (1.1 - 0.5 * depth), 0.006, 0.0, np.array((0.10, 0.06, 0.04)), light, steps=12, top=0.4)
                colour = np.array(((0.040, 0.060, 0.022), (0.060, 0.074, 0.026), (0.085, 0.055, 0.035))[dice.integers(3)])
                for px, py in path[2:]:
                    for way in (-1, 1):
                        sheet.dot(px + way * 0.010, py, 0.020, 0.008, colour * dice.uniform(0.7, 1.35), light, way * 0.6)
            else:
                y = edge * 0.40 * (1.05 - depth) * dice.uniform(0.8, 1.0)
                colour = np.array(((0.115, 0.125, 0.030), (0.085, 0.105, 0.028), (0.150, 0.145, 0.045))[dice.integers(3)])
                for k in range(7):
                    sheet.blade(place(x + dice.normal(0, 0.012)), y, dice.normal(x, 0.5), 0.035, 0.007, 0.0, colour * dice.uniform(0.7, 1.35), 0.55 + 0.6 * depth, steps=2, low=0.6, top=0.4)
    return sheet.finish(None)


def litter(seed: int) -> np.ndarray:
    """Eight things that lie on the ground, seen from above: dead leaves, needles, a twig, straw."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    browns = ((0.150, 0.085, 0.040), (0.200, 0.120, 0.058), (0.110, 0.066, 0.038), (0.250, 0.165, 0.085), (0.075, 0.048, 0.032))
    for tile in range(8):
        cx, cy = 0.25 + 0.5 * (tile % 4), 0.75 - 0.5 * (tile // 4)
        if tile < 4:  # broad leaves
            colour, wide = np.array(browns[tile]), (0.24, 0.17, 0.30, 0.12)[tile]
            bend = (0.25, -0.4, 0.1, 0.5)[tile]
            path = sheet.blade(cx, cy - 0.215, 0.0, 0.43, wide, bend, colour, 1.0, steps=16, shape=0.40, fold=0.13, low=1.0)
            for i in range(2, 14):
                for way in (-1, 1):  # veins
                    sheet.blade(*path[i], way * 0.9 + bend * i / 16, wide * 0.46 * math.sin(math.pi * min(1, (i + 2) / 17)), 0.0028, 0.2, colour * 0.62, 1.0, steps=3, low=1.0)
            sheet.blade(cx, cy - 0.24, 0.0, 0.44, 0.006, bend, colour * 1.5, 1.0, steps=16, low=1.0, shape=0.1)
            for i in range(22):  # spots of decay
                p = path[dice.integers(2, 13)]
                r = dice.uniform(0.005, 0.02)
                sheet.dot(p[0] + dice.normal(0, wide * 0.16), p[1], r, r, colour * dice.choice((0.5, 0.65, 1.3)), 1.0)
        elif tile == 4:  # needles
            for i in range(26):
                sheet.blade(cx + dice.normal(0, 0.06), cy + dice.normal(0, 0.06), dice.uniform(0, math.tau), dice.uniform(0.12, 0.20), 0.005, dice.normal(0, 0.2), np.array(browns[dice.integers(4)]), dice.uniform(0.7, 1.3), steps=3, low=1.0)
        elif tile == 5:  # twig
            path = sheet.blade(cx - 0.2, cy - 0.12, 1.05, 0.46, 0.016, 0.25, np.array((0.085, 0.066, 0.050)), 1.0, steps=10, shape=0.6, low=1.0, fold=0.3)
            for i, way in ((3, -0.8), (5, 0.7), (7, -0.6)):
                sheet.blade(*path[i], 1.2 + way, dice.uniform(0.1, 0.16), 0.008, 0.1, np.array((0.09, 0.07, 0.052)), 0.95, steps=4, low=1.0, fold=0.3)
        elif tile == 6:  # straw
            for i in range(20):
                sheet.blade(cx + dice.normal(0, 0.05), cy + dice.normal(0, 0.05), dice.uniform(0, math.tau), dice.uniform(0.10, 0.20), 0.009, dice.normal(0, 0.6), np.array(((0.30, 0.22, 0.12), (0.22, 0.15, 0.08))[i % 2]), dice.uniform(0.6, 1.2), steps=4, low=1.0)
        else:  # leaves of bamboo
            for i in range(7):
                sheet.blade(cx + dice.normal(0, 0.05), cy + dice.normal(0, 0.05), dice.uniform(0, math.tau), dice.uniform(0.15, 0.20), 0.030, dice.normal(0, 0.3), np.array(((0.32, 0.25, 0.15), (0.24, 0.17, 0.10), (0.16, 0.12, 0.06))[i % 3]), dice.uniform(0.8, 1.15), steps=6, shape=0.3, low=1.0)
    return sheet.finish(None)


def fronds(seed: int) -> np.ndarray:
    """Three leaves lying on their side, tips to the right: from the top ginger, sword fern, and a broad fern that is divided twice."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    greens = ((0.052, 0.098, 0.024), (0.070, 0.118, 0.028), (0.044, 0.082, 0.024))
    # Ginger: smooth, with veins that run obliquely forward from a pale rib.
    smooth, girth = np.array((0.050, 0.092, 0.026)), lambda x: 0.102 * math.sin(math.pi * min(1.0, max((x - 0.03) / 1.92, 0.0)) ** 0.85) ** 0.65
    for way in (-1, 1):
        sheet.pen.polygon([sheet.at(x, 0.875 + way * girth(x)) for x in np.linspace(0.03, 1.90, 50)] + [sheet.at(1.965, 0.875), sheet.at(0.03, 0.875)], fill=sheet.ink(smooth, 1.0 + 0.10 * way))
    for i in range(1, 38):
        x = 0.05 * i
        for way in (-1, 1):
            sheet.blade(x, 0.875, math.pi / 2 + way * 0.42, girth(x + 0.12) * 1.9, 0.0030, -way * 0.25, smooth * dice.choice((0.72, 1.28)), 1.0, steps=4, low=1.0)
    sheet.blade(0.0, 0.875, math.pi / 2, 1.92, 0.011, 0.0, np.array((0.115, 0.155, 0.055)), 1.0, steps=30, shape=0.1, low=1.0)
    # Sword fern: narrow leaflets on both sides, close together.
    for i in range(74):
        t = i / 73
        x, half = 0.10 + 1.86 * t, 0.112 * min(1.0, 0.45 + 3.0 * t) * (1 - max(0.0, (t - 0.55) / 0.45) ** 1.7) + 0.006
        for way in (-1, 1):
            colour = np.array(greens[dice.integers(3)]) * dice.uniform(0.8, 1.25)
            sheet.blade(x, 0.625, math.pi / 2 + way * (1.42 + dice.normal(0, 0.05)), half * dice.uniform(0.9, 1.06), 0.0215, -way * 0.18, colour, dice.uniform(0.85, 1.1), steps=5, shape=0.35, fold=0.14, low=1.0)
    sheet.blade(0.0, 0.625, math.pi / 2, 1.97, 0.008, 0.0, np.array((0.090, 0.085, 0.035)), 1.0, steps=30, shape=0.2, low=1.0)
    # Broad fern: every branch is a small frond again.
    for i in range(30):
        t = i / 29
        x, long = 0.30 + 1.64 * t, 0.245 * (1 - t) ** 0.72 * min(1.0, 0.72 + 1.6 * t) + 0.012
        for way in (-1, 1):
            angle, light = math.pi / 2 + way * (1.22 + dice.normal(0, 0.04)), dice.uniform(0.82, 1.15)
            branch = sheet.blade(x, 0.25, angle, long, 0.004, -way * 0.22, np.array((0.080, 0.095, 0.034)), light, steps=16, low=1.0)
            for k in range(1, 16):
                for turn in (-1, 1):
                    small = 0.030 * (1 - k / 17) * min(1.0, long / 0.12) + 0.004
                    sheet.blade(*branch[k], angle - way * 0.22 * (k / 16) + turn * 1.15, small, small * 0.42, 0.0, np.array(greens[dice.integers(3)]) * dice.uniform(0.8, 1.25), light, steps=3, shape=0.35, low=1.0)
    sheet.blade(0.0, 0.25, math.pi / 2, 1.95, 0.011, 0.0, np.array((0.105, 0.085, 0.040)), 1.0, steps=30, shape=0.1, low=1.0)
    return sheet.finish(None)


def ears(seed: int) -> np.ndarray:
    """A leaf of an elephant ear (Alocasia) on its long stem, tip to the right: a heart with a pale net of veins and a wavy rim."""
    sheet = Sheet(seed, False)
    dice = sheet.dice
    base = np.array((0.046, 0.088, 0.024))
    neck, tip = 0.98, 1.97
    outline = []
    for i in range(41):  # half the width along the leaf, from the lobes behind the stem to the tip
        t = i / 40
        x = neck - 0.17 + (tip - neck + 0.17) * t
        half = 0.42 * math.sin(math.pi * min(1.0, 0.06 + t ** 0.62 * 0.94)) ** 0.62 * (1 - 0.30 * t) * (1 + 0.018 * math.sin(t * 46))
        outline.append((x, half))
    for way in (-1, 1):
        notch = [(neck, 0.5), (neck - 0.07, 0.5 + way * 0.035), (neck - 0.14, 0.5 + way * 0.08)] + [(x, 0.5 + way * half) for x, half in outline] + [(tip, 0.5)]
        sheet.pen.polygon([sheet.at(x, y) for x, y in notch], fill=sheet.ink(base, 1.0 + 0.10 * way))
    vein = np.array((0.105, 0.150, 0.050))
    for way in (-1, 1):
        for k in range(8):
            x = neck + 0.02 + (tip - neck) * 0.82 * (k / 8) ** 1.1
            half = float(np.interp(x + 0.10, [p[0] for p in outline], [p[1] for p in outline]))
            angle = math.pi / 2 + way * (1.95 if k == 0 else 1.10)
            for shift in (0.014, 0.026):  # the blade swells between its veins
                sheet.blade(x + shift, 0.5, angle, half * (0.8 if k == 0 else 1.0), 0.026, -way * 0.35, base * (1.22 if shift < 0.02 else 0.86), 1.0, steps=8, shape=0.4, low=1.0, fold=0.0)
            sheet.blade(x, 0.5, angle, half * (0.85 if k == 0 else 1.02), 0.0075, -way * 0.35, vein, 1.0, steps=8, shape=0.1, low=1.0)
    for i in range(26):  # holes and spots
        x, y = neck + dice.uniform(0.05, 0.6), 0.5 + dice.normal(0, 0.09)
        r = dice.uniform(0.004, 0.013)
        sheet.dot(x, y, r * 1.6, r, base * dice.choice((0.45, 1.5)) + np.array((0.02, 0.01, 0.0)), 1.0, dice.uniform(0, 3))
    sheet.blade(neck, 0.5, math.pi / 2, (tip - neck) * 0.97, 0.014, 0.0, vein, 1.0, steps=16, shape=0.1, low=1.0)
    sheet.blade(0.0, 0.5, math.pi / 2, neck + 0.02, 0.055, 0.0, np.array((0.075, 0.105, 0.036)), 1.0, steps=16, shape=0.02, low=1.0, fold=0.25)
    return sheet.finish(None)


# The order is the layer number; ground_cover.gd knows it too.
LAYERS = ((turf, 11), (turf, 12), (meadow, 21), (meadow, 22), (tussock, 31), (bamboo, 41), (rice, 51), (stems, 61),
          (silvergrass, 71), (weeds, 81), (flowers, 91), (lupins, 101), (heath, 111), (litter, 121), (fronds, 131), (ears, 141))


def _paint(number: int) -> np.ndarray:
    maker, seed = LAYERS[number]
    return maker(seed)


def install(log=print) -> None:
    with ProcessPoolExecutor(3) as pool:
        strip = np.concatenate(list(pool.map(_paint, range(len(LAYERS)))))
    FOLDER.mkdir(parents=True, exist_ok=True)
    Image.fromarray(strip, "RGBA").save(FOLDER / "turf.png", compress_level=6)
    (FOLDER / "turf.png.import").write_text(IMPORT.format(count=len(LAYERS)), "utf-8")
    log(f"{len(LAYERS)} pictures of grass and herbs")
