"""How the camera turns light into the colours of a picture, as a table for the game.

Measured light goes in with the middle grey of a grey card (18 %) at 0.18. What comes out is a picture as cameras develop it: the grey card in the
middle, about 1.4 times the contrast of the scene, true blacks five stops down, light that fades softly into white four stops up,
strong light that loses its colour, and deep shade that is a little cooler and paler.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "sky" / "film.land"
SIZE = 48
BRIGHTEST = 12.0  # tonemap_white of the game. Before the table the game squeezes light with Reinhard's curve, so that all of it fits in.
GREY = 0.18
CONTRAST, WHITE, BEND, LIFT = 1.42, 4.0, 1.35, 0.45
LUMINANCE = np.array([0.2126, 0.7152, 0.0722])


def curve(light: np.ndarray) -> np.ndarray:
    """One channel of the picture, linear. A power below the middle, a shoulder above it."""
    toe = light**CONTRAST
    toe = toe / (toe + GREY**CONTRAST * (1 / GREY - 1))
    toe = toe * (1 + LIFT * np.clip(1 - light / GREY, 0, 1) ** 2)  # the cameras of today brighten shade
    rise = lambda x: CONTRAST * np.maximum(x - GREY, 0) / (1 + (CONTRAST * np.maximum(x - GREY, 0) / (1 - GREY)) ** BEND) ** (1 / BEND)
    return np.where(light < GREY, toe, np.minimum(GREY + rise(light) * (1 + (1 - GREY - rise(WHITE)) / rise(WHITE) * np.clip(light / WHITE, 0, 1)), 1))


def develop(light: np.ndarray) -> np.ndarray:
    """Picture (linear, 0 to 1) from light."""
    mixed = lambda share: np.eye(3) * (1 - share) + share * np.outer(np.ones(3), LUMINANCE)
    picture = curve(light @ mixed(0.16).T) @ np.linalg.inv(mixed(0.10)).T
    # Cameras draw a clear sky a little nearer to cyan than it is and brighter, and leaves nearer to yellow: they see some of the deep red
    # that leaves throw back and eyes do not. On photographs of the campus red is 0.88 of green in lawns and crowns.
    red, green, blue = (picture[..., i : i + 1] for i in range(3))
    picture = picture + np.maximum(blue - np.maximum(red, green), 0) * np.array([0.0, 0.16, 0.16])
    picture = picture + np.maximum(green - np.maximum(red, blue), 0) * np.array([0.42, 0.0, -0.04])
    grey = (picture @ LUMINANCE)[..., None]
    deep = 1 - np.clip(grey / 0.05, 0, 1) ** 0.5
    picture = grey + (picture - grey) * (1 - 0.25 * deep)
    picture = picture * (1 + deep * 0.5 * np.array([-0.05, 0.0, 0.08]))
    return np.clip(picture, 0, 1)


def make(target: Path = TARGET) -> Path:
    from .region import files

    screen = (np.arange(SIZE) + 0.5) / SIZE
    screen[0] = 0.0  # the game cuts off half a cell at both ends
    screen[-1] = 1.0
    squeezed = np.where(screen <= 0.04045, screen / 12.92, ((screen + 0.055) / 1.055) ** 2.4)
    w = BRIGHTEST**2  # y = x (1 + x / w) / (1 + x), solved for x
    light = ((squeezed - 1) * w + np.sqrt(((squeezed - 1) * w) ** 2 + 4 * w * squeezed)) / 2
    blue, green, red = np.meshgrid(light, light, light, indexing="ij")
    picture = develop(np.stack([red, green, blue], -1))
    picture = np.where(picture <= 0.0031308, picture * 12.92, 1.055 * picture ** (1 / 2.4) - 0.055)
    files.write(target, {"film": np.concatenate([picture, np.ones(picture.shape[:3] + (1,))], -1).astype(np.float16)}, {"size": SIZE, "white": BRIGHTEST})
    return target
