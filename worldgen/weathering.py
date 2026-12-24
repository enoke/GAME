"""Traces that weather leaves on walls, as one picture for all surfaces, which stone each point of a wall texture belongs to, and a wall of pressed brick.

Everything here is drawn by rules, nothing is downloaded. The picture repeats without a seam. Its channels:
red large soft stains, green rain that ran down (6 m of wall), blue blotches with ragged edges such as lichen and algae, alpha fine grain.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

SIDE, METRES = 1024, 6.0
# Usual height of a stone in the wall textures that have any, as a share of the picture.
STONES = {"stone_blocks": 0.083, "cobble": 0.11}


def field(rng, side: int, slope: float, low: float = 1.0, high: float = 1e9) -> np.ndarray:
    """Noise that repeats, with waves between low and high per picture, as evenly spread numbers from 0 to 1."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(side, 1 / side), np.fft.fftfreq(side, 1 / side)))
    power = np.where((f >= low) & (f <= high), np.maximum(f, 1.0) ** -slope, 0.0)
    wave = np.fft.ifft2(np.fft.fft2(rng.standard_normal((side, side))) * power).real
    rank = np.empty(side * side, np.float32)
    rank[np.argsort(wave, axis=None)] = np.linspace(0, 1, side * side, dtype=np.float32)
    return rank.reshape(side, side)


def runs(rng, side: int = SIDE, metres: float = METRES) -> np.ndarray:
    """Rain that ran down a wall: thin threads and broad veils, dark where they begin and fading on their way."""
    sheet, scale = np.zeros((side, side), np.float32), side / metres
    for count, width, long, strength in ((420, (0.006, 0.022), 0.9, 0.55), (90, (0.03, 0.10), 1.3, 0.38), (26, (0.12, 0.45), 1.8, 0.30)):
        for _ in range(count):
            half = rng.uniform(*width) * scale
            length = int(min(rng.lognormal(np.log(long), 0.5) * scale, side - 1))
            y = np.arange(length)
            way = ndimage.gaussian_filter1d(rng.standard_normal(length + 60), 22)[30:30 + length].cumsum() * half * 0.045
            x0, reach = rng.uniform(0, side), int(half * 2.5) + 3
            x = np.arange(-reach, reach + 1)
            fade = np.minimum(y / (half * 1.5 + 2), 1) * (1 - y / length) ** 0.8 * (0.65 + 0.35 * np.sin(y / scale * rng.uniform(2, 9) + rng.uniform(0, 6)))
            narrow = half * (1 - 0.45 * y / length)
            body = np.clip(1.5 - np.abs(x[None] - way[:, None]) / narrow[:, None], 0, 1) * fade[:, None] * strength * rng.uniform(0.3, 1.0)
            rows, cols = (y + int(rng.uniform(0, side))) % side, (x + int(x0)) % side
            sheet[np.ix_(rows, cols)] = 1 - (1 - sheet[np.ix_(rows, cols)]) * (1 - body.astype(np.float32))
    return np.clip(sheet * (0.75 + 0.5 * field(rng, side, 0.9, 12)), 0, 1)


def stones(height: np.ndarray, size: float, side: int = 512) -> np.ndarray:
    """A number for every stone of a wall texture, so that the game can give each one a tone of its own. Joints are 0.

    size is the usual height of a stone as a share of the picture. Joints lie lower than what is around them.
    """
    step = height.shape[0] // side
    h = height[: side * step, : side * step].reshape(side, step, side, step).mean((1, 3))
    h = np.pad(h, side // 4, mode="wrap")  # stones that go over the border of the picture are one and the same
    reach = size * side
    around = ndimage.gaussian_filter(h, reach * 0.45)
    spread = np.sqrt(ndimage.gaussian_filter((h - around) ** 2, reach * 0.8))
    joint = ndimage.gaussian_filter(h, 0.7) < around - 0.55 * spread
    body = ndimage.binary_fill_holes(ndimage.binary_opening(~joint, iterations=2))  # pits in a stone are not joints
    deep = ndimage.distance_transform_edt(body)
    label, count = ndimage.label(deep > reach * 0.27)  # the middles of the stones do not touch each other
    near = ndimage.distance_transform_edt(label == 0, return_distances=False, return_indices=True)
    label = label[tuple(near)]
    cut = slice(side // 4, side // 4 + side)
    label, joint = label[cut, cut], ~body[cut, cut]
    parent = np.arange(count + 1)
    for one, other, solid in ((label[0], label[-1], ~(joint[0] | joint[-1])), (label[:, 0], label[:, -1], ~(joint[:, 0] | joint[:, -1]))):
        for a in np.unique(one[solid]):
            b, much = np.unique(other[solid & (one == a)], return_counts=True)
            if much.max() > reach * 0.4:
                parent[parent == parent[a]] = parent[b[much.argmax()]]
    number = 0.15 + 0.85 * np.random.default_rng(7).random(count + 1)
    return np.where(joint, 0, number[parent[label]] * 255).astype(np.uint8)


def bricks(side: int = 1024) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """1.76 m of a wall of pressed bricks, 21 x 6 cm, laid in turn along and across: colour and height, normals and roughness, numbers.

    Faces are flat and nearly even, the joints are thin and lie a few millimetres back.
    """
    rng = np.random.default_rng(11)
    metres, courses, joint = 1.76, 24, 0.0095
    scale = side / metres
    x, y = np.meshgrid((np.arange(side) + 0.5) / scale, (np.arange(side) + 0.5) / scale)
    fine, middle, soft = field(rng, side, 0.6, 60), field(rng, side, 1.2, 12, 200), field(rng, side, 1.6, 3, 40)
    wobble = (field(rng, side, 1.3, 10, 110) - 0.5) * 0.0018
    high = metres / courses
    row = np.floor(y / high).astype(int)
    long = np.where(row % 2 == 0, 0.22, 0.11)
    shift = np.where(row % 2 == 0, 0.055, 0.0) + rng.normal(0, 0.002, courses)[row]
    column = np.floor((x + shift) / long)
    number = row * 16 + (column % np.round(metres / long)).astype(int)
    of = lambda low, top: rng.uniform(low, top, courses * 16)[number]
    # How far a point lies inside its brick, whose size is never quite the same.
    across = long / 2 - np.abs((x + shift) - (column + 0.5) * long + of(-0.0012, 0.0012)) - joint / 2
    along = high / 2 - np.abs(y - (row + 0.5) * high + of(-0.0008, 0.0008)) - joint / 2
    corner = np.hypot(np.maximum(0.004 - across, 0), np.maximum(0.004 - along, 0))  # edges are a little round
    lap = np.minimum(np.minimum(across, along), 0.004 - corner) + wobble - np.where(middle > 0.93, 0.0035, 0.0) * (np.minimum(across, along) < 0.006)
    body = np.clip(lap / 0.0012 + 0.5, 0, 1)
    burnt = rng.random(courses * 16)
    tone = np.exp(rng.normal(0, 0.10, courses * 16)) * np.where(burnt < 0.07, 0.62, 1.0)
    hue = np.exp(np.c_[rng.normal(0, 0.05, courses * 16), rng.normal(0, 0.03, courses * 16), np.where(burnt < 0.07, 0.28, 0) + rng.normal(0, 0.05, courses * 16)])
    face = (tone[number] * (0.86 + 0.20 * middle + 0.10 * fine + 0.10 * (soft - 0.5)) * (1 - 0.18 * np.exp(-np.maximum(lap, 0) / 0.004)))[..., None] * hue[number]
    pits = np.clip((field(rng, side, 0.8, 50, 260) - 0.992) / 0.004, 0, 1)
    face *= (1 - 0.5 * pits)[..., None]
    mortar = (1.0 + 0.25 * middle + 0.25 * fine)[..., None] * np.ones(3)
    colour = np.where(body[..., None] > 0, body[..., None] * face + (1 - body[..., None]) * mortar, mortar)
    level = body * (0.0045 + of(-0.0006, 0.0006) + 0.0005 * middle + 0.0002 * fine) + (1 - body) * (0.0012 * middle + 0.0006 * fine) - 0.0010 * pits
    level = ndimage.gaussian_filter(level, 0.7, mode="wrap")
    slope = [(np.roll(level, -1, a) - np.roll(level, 1, a)) * scale / 2 for a in (1, 0)]
    slope[0] += of(-0.010, 0.010) * body
    slope[1] += of(-0.012, 0.012) * body
    normal = np.dstack([-slope[0], slope[1], np.ones_like(level)])  # pictures run down, the normals point up
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    rough = body * (0.80 + 0.12 * middle) + (1 - body) * 0.95
    height = np.clip((level - level.min()) / (np.percentile(level, 99) - level.min()), 0.02, 1)
    numbers = np.where(body > 0.5, 38 + 217 * rng.random(courses * 16)[number], 0)
    return np.dstack([colour, height]), np.dstack([normal * 0.5 + 0.5, rough]), numbers


def draw(target: Path) -> None:
    rng = np.random.default_rng(3)
    soft = 0.7 * field(rng, SIDE, 1.9, 1, 60) + 0.3 * field(rng, SIDE, 1.2, 6)
    ragged = np.clip((0.62 * field(rng, SIDE, 1.5, 5, 90) + 0.38 * field(rng, SIDE, 0.9, 30) - 0.5) * 2.4 + 0.42, 0, 1)
    sheet = np.dstack([soft, runs(rng), ragged, field(rng, SIDE, 0.75, 8)])
    Image.fromarray((np.clip(sheet, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(target, compress_level=6)


def install(folder: Path, note: str) -> None:
    """Write what is missing. note is the text of the import settings of the game."""
    target = folder / "weather.png"
    if not target.exists():
        draw(target)
        target.with_name(target.name + ".import").write_text(note.format(name=f"{folder.name}/{target.name}"), "utf-8")
    if not (folder / "brick_stones.png").exists():
        from .materials import _write, neutral  # imports this module
        from .colour import encode

        colour, normal, numbers = bricks()
        _write(folder, "brick", [np.dstack([neutral(encode(np.clip(colour[..., :3] * 0.3, 0, 1)) / 255), (colour[..., 3] * 255).astype(np.uint8)]), (normal * 255 + 0.5).astype(np.uint8)])
        target = folder / "brick_stones.png"
        Image.fromarray(numbers.astype(np.uint8), "L").save(target, compress_level=6)
        target.with_name(target.name + ".import").write_text(note.format(name=f"{folder.name}/{target.name}"), "utf-8")
    for key, size in STONES.items():
        target = folder / f"{key}_stones.png"
        if not target.exists():
            height = np.asarray(Image.open(folder / f"{key}_alb_ht.png"))[..., 3].astype(np.float32) / 255
            Image.fromarray(stones(height, size), "L").save(target, compress_level=6)
            target.with_name(target.name + ".import").write_text(note.format(name=f"{folder.name}/{target.name}"), "utf-8")
