"""Pictures of twigs. Single leaves come from CC0 scans of Poly Haven, and are arranged here on stems.

Every layer is one square card. The stem starts in the middle of the lower edge.
"""

from __future__ import annotations

import io
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
import requests
from PIL import Image, ImageDraw
from scipy import ndimage

from ..colour import encode, luminance, to_linear
from ..config import USER_AGENT
from ..sources.http import request_json

SIDE = 512
SOURCES = {"jacaranda_tree": ("leaves_diff", "leaves_alpha"), "island_tree_01": ("leaves_diff", "leaves_alpha"), "fir_tree_01": ("twig_diff", "twig_alpha"), "pine_tree_01": ("twig_diff", "twig_alpha"),
           "searsia_lucida": ("Diffuse", "Alpha"), "shrub_02": ("Diffuse", "Alpha"), "shrub_03": ("Diffuse", "Alpha"), "fern_02": ("Diffuse", "Alpha")}
# Parts of the scans that hold clean leaves: left, top, right, bottom in shares of the picture, and the angle that turns the tip upwards.
CROPS = {
    "broad": [("island_tree_01", (0.0, 0.0, 0.14, 0.40), 0), ("island_tree_01", (0.15, 0.0, 0.33, 0.40), 0), ("island_tree_01", (0.18, 0.56, 0.36, 1.0), 0), ("island_tree_01", (0.0, 0.62, 0.17, 0.97), 0)],
    "heart": [("shrub_03", (0.02, 0.28, 0.32, 0.65), 0), ("shrub_03", (0.46, 0.58, 0.77, 0.93), 0), ("shrub_03", (0.31, 0.10, 0.51, 0.36), 0)],
    "narrow": [("shrub_02", (0.16, 0.28, 0.33, 0.86), 0), ("shrub_02", (0.50, 0.30, 0.66, 0.86), 0), ("shrub_02", (0.67, 0.38, 0.80, 0.83), -12)],
    "round": [("searsia_lucida", (0.03, 0.18, 0.19, 0.40), 0), ("searsia_lucida", (0.17, 0.22, 0.34, 0.42), 28), ("searsia_lucida", (0.35, 0.22, 0.51, 0.42), -35)],
    "pinnate": [("jacaranda_tree", (0.14, 0.02, 1.0, 0.48), 88), ("jacaranda_tree", (0.24, 0.57, 1.0, 1.0), -86)],
    "fir": [("fir_tree_01", (0.30, 0.38, 0.64, 0.79), 0), ("fir_tree_01", (0.63, 0.44, 0.97, 0.83), 0), ("fir_tree_01", (0.65, 0.03, 0.94, 0.37), 0)],
    "pine": [("pine_tree_01", (0.03, 0.03, 0.185, 0.40), 0)],
    "fern": [("fern_02", (0.08, 0.10, 0.25, 0.96), 0), ("fern_02", (0.31, 0.01, 0.46, 0.78), 0), ("fern_02", (0.70, 0.10, 0.85, 0.92), 0)],
}


@dataclass(frozen=True)
class Card:
    leaf: str
    size: float  # length of a leaf in shares of the card
    colour: tuple[float, float, float]  # linear average colour of the leaves
    side_stems: int = 7
    per_stem: int = 7
    angle: float = 55.0  # between the main stem and its side stems
    reach: float = 0.42  # length of the longest side stem
    droop: float = 0.0  # 1 lets the leaves hang down
    narrow: float = 1.0  # stretches the leaves across


# The order is the layer number.
CARDS = {
    "broadleaf": Card("broad", 0.095, (0.044, 0.066, 0.025), side_stems=17, per_stem=13),
    "banyan": Card("broad", 0.080, (0.031, 0.050, 0.021), side_stems=19, per_stem=14),
    "sweetgum": Card("heart", 0.105, (0.054, 0.082, 0.028), side_stems=14, per_stem=10),
    "pinnate": Card("pinnate", 0.36, (0.056, 0.086, 0.030), side_stems=18, per_stem=2, reach=0.24),
    "fir": Card("fir", 0.24, (0.024, 0.040, 0.022), side_stems=17, per_stem=5, angle=54, reach=0.36),
    "pine": Card("pine", 0.20, (0.034, 0.052, 0.026), side_stems=16, per_stem=5, angle=50, reach=0.36),
    "bamboo": Card("narrow", 0.15, (0.062, 0.088, 0.032), side_stems=19, per_stem=11, droop=0.75, narrow=0.55),
    "palm": Card("", 0.0, (0.040, 0.062, 0.022)),
    "cherry": Card("round", 0.085, (0.050, 0.074, 0.030), side_stems=14, per_stem=11),
    "shrub": Card("round", 0.115, (0.042, 0.062, 0.025), side_stems=14, per_stem=9),
    "cypress": Card("pinnate", 0.20, (0.054, 0.084, 0.030), side_stems=22, per_stem=4, reach=0.28, narrow=0.6),
    "fern": Card("fern", 0.80, (0.045, 0.074, 0.024), side_stems=5, per_stem=0),
    "reed": Card("", 0.0, (0.105, 0.105, 0.055)),
}
LAYERS = list(CARDS)


def _download(name: str) -> tuple[str, Image.Image]:
    files = request_json("GET", f"https://api.polyhaven.com/files/{name}")
    pictures = []
    for part in SOURCES[name]:
        entry = files[part]["1k"]
        reply = requests.get((entry.get("jpg") or entry["png"])["url"], headers={"User-Agent": USER_AGENT}, timeout=60)
        reply.raise_for_status()
        pictures.append(Image.open(io.BytesIO(reply.content)))
    whole = pictures[0].convert("RGB")
    whole.putalpha(pictures[1].convert("L").resize(whole.size))
    return name, whole


def _sprites(scans: dict[str, Image.Image]) -> dict[str, list[Image.Image]]:
    """Single leaves, tip up, cut close to their outline."""
    result = {}
    for kind, crops in CROPS.items():
        result[kind] = []
        for name, (left, top, right, bottom), turn in crops:
            scan = scans[name]
            part = scan.crop(tuple(round(v * scan.size[i % 2]) for i, v in enumerate((left, top, right, bottom))))
            alpha = np.asarray(part.getchannel("A")) > 110
            if kind in ("broad", "heart", "narrow", "round"):  # scraps of the scan stick to the leaves
                alpha = ndimage.binary_opening(alpha, iterations=2)
            label, count = ndimage.label(ndimage.binary_dilation(alpha, iterations=3))
            if not count:
                raise ValueError(f"no leaf found in {name}")
            keep = label == 1 + int(np.argmax(ndimage.sum(alpha, label, range(1, count + 1))))
            part.putalpha(Image.fromarray(np.where(keep & alpha, np.asarray(part.getchannel("A")), 0).astype(np.uint8)))
            part = part.rotate(turn, Image.BICUBIC, expand=True)
            result[kind].append(part.crop(part.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox()))
    return result


def _paste(sheet: Image.Image, leaf: Image.Image, foot, angle: float, length: float, narrow: float, light: float) -> None:
    """Put a leaf with its stalk on foot, pointing to angle (0 is up, clockwise)."""
    k = length / leaf.size[1]
    leaf = leaf.resize((max(2, round(leaf.size[0] * k * narrow)), max(2, round(length))), Image.LANCZOS)
    rgb = Image.eval(leaf.convert("RGB"), lambda v: min(255, int(v * light)))
    rgb.putalpha(leaf.getchannel("A"))
    square = Image.new("RGBA", (2 * leaf.size[1] + 4,) * 2)
    square.paste(rgb, (square.size[0] // 2 - leaf.size[0] // 2, square.size[1] // 2 - leaf.size[1]))
    square = square.rotate(-angle, Image.BICUBIC)
    sheet.alpha_composite(square, (int(foot[0]) - square.size[0] // 2, int(foot[1]) - square.size[1] // 2)) if min(int(foot[0]), int(foot[1])) - square.size[0] // 2 >= 0 else None


def _twig(card: Card, leaves: list[Image.Image], dice: np.random.Generator) -> Image.Image:
    pad = SIDE // 2  # leaves may reach over the edge while drawing
    sheet = Image.new("RGBA", (SIDE + 2 * pad,) * 2)
    pen = ImageDraw.Draw(sheet)
    wood = (78, 66, 44, 255)
    at = lambda x, y: (pad + x * SIDE, pad + (1 - y) * SIDE)
    along = np.linspace(0, 0.86, 24)
    bend = 0.05 * np.sin(along * 4 + dice.uniform(0, 6))
    if card.per_stem:
        pen.line([at(0.5 + b, y) for b, y in zip(bend, along)], fill=wood, width=5)
    jobs = []
    for i in range(card.side_stems):
        y = 0.10 + 0.72 * (i + dice.uniform(0, 0.6)) / card.side_stems
        x = 0.5 + float(np.interp(y, along, bend))
        side = 1 if i % 2 else -1
        turn = side * (card.angle + dice.uniform(-12, 12)) * (1 - 0.35 * y)
        reach = card.reach * (1.05 - 0.75 * y) * dice.uniform(0.85, 1.1)
        end = (x + np.sin(np.radians(turn)) * reach, y + np.cos(np.radians(turn)) * reach)
        if card.per_stem:
            pen.line([at(x, y), at(*end)], fill=wood, width=3)
        for j in range(card.per_stem):
            t = (j + 1) / card.per_stem
            spot = (x + (end[0] - x) * t, y + (end[1] - y) * t)
            lean = turn + (0 if j == card.per_stem - 1 else (45 if j % 2 else -45)) + dice.uniform(-18, 18)
            if card.droop:
                lean = lean + (180 * np.sign(lean) - lean) * card.droop * dice.uniform(0.7, 1.0)
            jobs.append((spot, lean, card.size * dice.uniform(0.8, 1.15)))
    if card.leaf == "fern":  # fronds rise from one point
        jobs = [((0.5, 0.02), a + dice.uniform(-6, 6), card.size * dice.uniform(0.75, 1.0)) for a in np.linspace(-62, 62, card.side_stems)]
    else:
        jobs.append(((0.5 + bend[-1], 0.84), dice.uniform(-8, 8), card.size * 0.9))
    for spot, lean, size in jobs:
        _paste(sheet, leaves[int(dice.integers(len(leaves)))], at(*spot), lean, size * SIDE, card.narrow, dice.uniform(0.75, 1.2))
    if card.leaf == "fern":
        return sheet.crop((pad, pad, pad + SIDE, pad + SIDE))
    # A margin on all sides but the foot, so no leaf is cut off in a straight line.
    margin = round(0.09 * SIDE)
    return sheet.crop((pad - margin, pad - 2 * margin, pad + SIDE + margin, pad + SIDE)).resize((SIDE, SIDE), Image.LANCZOS)


def _palm(dice: np.random.Generator) -> Image.Image:
    """A feather-shaped frond along the card."""
    big = Image.new("RGBA", (SIDE * 2,) * 2)
    pen = ImageDraw.Draw(big)
    n = SIDE * 2
    for i in range(150):
        t = i / 150
        y, side = n * (0.98 - 0.94 * t), 1 if i % 2 else -1
        length = n * 0.44 * np.sin(np.pi * min(1, 0.12 + 0.86 * t) ** 0.8) * dice.uniform(0.9, 1.05)
        turn = np.radians(66 - 42 * t + dice.uniform(-5, 5))
        tip = (n / 2 + side * np.sin(turn) * length, y - np.cos(turn) * length)
        middle = ((n / 2 + tip[0]) / 2, (y + tip[1]) / 2 - 6)
        shade = dice.uniform(0.75, 1.15)
        colour = (int(88 * shade), int(118 * shade), int(52 * shade), 255)
        pen.polygon([(n / 2, y - 5), middle, tip, (middle[0], middle[1] + 13), (n / 2, y + 5)], fill=colour)
    pen.line([(n / 2, n), (n / 2, n * 0.03)], fill=(150, 150, 92, 255), width=9)
    return big.resize((SIDE, SIDE), Image.LANCZOS)


def _reed(dice: np.random.Generator) -> Image.Image:
    """Silvergrass: arching blades and a few pale plumes."""
    big = Image.new("RGBA", (SIDE * 2,) * 2)
    pen, n = ImageDraw.Draw(big), SIDE * 2
    for i in range(80):
        plume = i % 11 == 0
        lean, height = dice.uniform(-1, 1) * (0.35 if plume else 1.0), dice.uniform(0.75, 0.97) if plume else dice.uniform(0.4, 0.82)
        t = np.linspace(0, 1, 14)
        x = n / 2 + n * (0.05 * lean + 0.42 * lean * t**2.2)
        y = n * (1 - height * (t - 0.18 * abs(lean) * t**3))
        shade = dice.uniform(0.7, 1.2)
        colour = (int(116 * shade), int(126 * shade), int(66 * shade), 255)
        width = 4 if plume else 9
        for a in range(13):
            pen.line([(x[a], y[a]), (x[a + 1], y[a + 1])], fill=colour, width=max(2, round(width * (1 - 0.8 * t[a]))))
        if plume:
            for _ in range(90):
                k = dice.uniform(0.72, 1.0)
                px, py = np.interp(k, t, x), np.interp(k, t, y)
                pen.line([(px, py), (px + dice.uniform(-16, 26), py - dice.uniform(6, 34))], fill=(206, 194, 168, 255), width=2)
    return big.resize((SIDE, SIDE), Image.LANCZOS)


def _settle(picture: Image.Image, colour) -> np.ndarray:
    """Give the leaves their average colour, and spread it under the clear parts so that no dark rim shows."""
    data = np.asarray(picture, np.float32) / 255
    alpha, rgb = data[..., 3], to_linear(data[..., :3])
    ink = alpha > 0.5
    average = rgb[ink].mean(0)
    rgb = rgb * (luminance(np.array(colour)) / luminance(average))
    hue = np.array(colour) / np.maximum(rgb[ink].mean(0), 1e-4)
    rgb = rgb * (0.45 + 0.55 * hue)  # keep part of the scanned differences
    row, col = ndimage.distance_transform_edt(~ink, return_distances=False, return_indices=True)
    rgb = np.where(ink[..., None], rgb, rgb[row, col])
    return np.dstack([encode(np.clip(rgb, 0, 1)), (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])


def make() -> list[Image.Image]:
    """One picture per layer."""
    with ThreadPoolExecutor(4) as pool:
        sprites = _sprites(dict(pool.map(_download, SOURCES)))
    result = []
    for number, (name, card) in enumerate(CARDS.items()):
        dice = np.random.default_rng(100 + number)
        picture = _palm(dice) if name == "palm" else _reed(dice) if name == "reed" else _twig(card, sprites[card.leaf], dice)
        result.append(Image.fromarray(_settle(picture, card.colour), "RGBA"))
    return result
