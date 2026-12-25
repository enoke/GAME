"""Colour of the clear sky and of the sun, from the scattering of light in air, dust and ozone.

The sky is computed once for all heights of the sun, wave length by wave length, and the game reads the result as a table.
Several bounces of light are added as in Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique" (2020).
Unit: sunlight outside of the air has the strength 1, and a white sheet under a light of strength 1 shines with 1 (so pi is left out, as Godot does).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "sky" / "sky.land"
GROUND, TOP = 6360.0e3, 6450.0e3
SUN = np.array([-16, -13, -11, -9, -7.5, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4.5, 6, 8, 10.5, 14, 18, 23, 29, 36, 45, 55, 66, 78, 90.0])  # degrees
DUST = np.array([0.05, 0.05, 0.11, 0.30])  # share of light that dust takes out of a ray from the zenith at the sea, as -ln
EYE = np.array([3000.0, 60.0, 60.0, 60.0])  # metres above the sea. High mountains stand above the dust and a third of the air: their sky is deep blue.
ROWS, COLUMNS = 64, 32  # height above the horizon and direction from the sun, both finer near 0

WAVES = np.arange(380.0, 721.0, 20.0)  # nm
# Every 20 nm from 380: sunlight in W/m2/nm and the cross section of ozone in 1e-25 m2.
SUNLIGHT = np.array([1.01249, 1.72765, 1.6887, 1.91198, 2.02042, 1.93377, 1.91686, 1.8685, 1.85149, 1.8341, 1.8147, 1.7533, 1.68194, 1.6048, 1.55622, 1.474, 1.41018, 1.34188])
OZONE = np.array([0.00282, 0.01527, 0.0552, 0.1582, 0.3669, 0.7752, 1.48, 2.139, 3.091, 4.266, 4.398, 5.019, 3.74, 2.662, 1.852, 1.209, 0.7455, 0.5105])
AIR = 1.24062e-6 * (WAVES / 1000) ** -4  # per metre at the sea
AIR_HIGH, DUST_HIGH = 8000.0, 1300.0


def _colour(spectrum: np.ndarray) -> np.ndarray:
    """Linear sRGB of a spectrum along the last axis, seen by a camera that is set to daylight."""
    bell = lambda middle, left, right: np.exp(-0.5 * ((WAVES - middle) / np.where(WAVES < middle, left, right)) ** 2)
    eye = np.stack([  # Wyman, Sloan, Shirley: Simple Analytic Approximations to the CIE XYZ Color Matching Functions
        1.056 * bell(599.8, 37.9, 31.0) + 0.362 * bell(442.0, 16.0, 26.7) - 0.065 * bell(501.1, 20.4, 26.2),
        0.821 * bell(568.8, 46.9, 40.5) + 0.286 * bell(530.9, 16.3, 31.1),
        1.217 * bell(437.0, 11.8, 36.0) + 0.681 * bell(459.0, 26.0, 13.8)], 1)
    screen = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    return spectrum @ eye @ screen.T


def _layers(height):
    """Scattering by air, scattering by dust and what is lost in total, per metre."""
    air = np.exp(-height / AIR_HIGH)[..., None] * AIR
    dust = np.exp(-height / DUST_HIGH)[..., None] * _dust / DUST_HIGH * (WAVES / 550) ** -1.2
    ozone = np.clip(1 - np.abs(height - 25e3) / 15e3, 0, 1)[..., None] * (320 * 2.687e20 / 15e3 * 1e-25) * OZONE
    return air, dust * 0.93, air + dust + ozone


def _way(height, up):
    """Metres to the edge of the air, or to the ground if it is in the way."""
    r = GROUND + height
    ground = r * r * (up * up - 1) + GROUND**2
    hits = (up < 0) & (ground > 0)
    return np.where(hits, -r * up - np.sqrt(np.maximum(ground, 0)), -r * up + np.sqrt(np.maximum(r * r * (up * up - 1) + TOP**2, 0))), hits


def _along(height, up, steps):
    """Points on rays, denser near the eye: distances, thickness of the slices, heights."""
    way, _ = _way(height, up)
    edge = np.linspace(0, 1, steps + 1) ** 2
    t = (edge[1:] + edge[:-1]) / 2 * way[..., None]
    r = GROUND + height[..., None]
    return t, np.diff(edge) * way[..., None], np.maximum(np.sqrt(r * r + t * t + 2 * r * t * up[..., None]) - GROUND, 0)


class _Table:
    """Values over height above the sea and sine of the height of the sun."""

    def __init__(self, make, heights: int, ups: int):
        self.shape = heights, ups
        h, u = np.meshgrid((np.arange(heights) / (heights - 1)) ** 2 * (TOP - GROUND), self._up(np.arange(ups) / (ups - 1)), indexing="ij")
        self.values = make(h, u)

    @staticmethod
    def _up(x):
        return np.sign(x - 0.5) * (2 * np.abs(x - 0.5)) ** 2  # finer near the horizon

    def __call__(self, height, up):
        a = np.sqrt(np.clip(height / (TOP - GROUND), 0, 1)) * (self.shape[0] - 1)
        b = (np.sign(up) * np.sqrt(np.abs(np.clip(up, -1, 1))) / 2 + 0.5) * (self.shape[1] - 1)
        i, j = np.minimum(a.astype(int), self.shape[0] - 2), np.minimum(b.astype(int), self.shape[1] - 2)
        p, q = (a - i)[..., None], (b - j)[..., None]
        v = self.values
        return (v[i, j] * (1 - q) + v[i, j + 1] * q) * (1 - p) + (v[i + 1, j] * (1 - q) + v[i + 1, j + 1] * q) * p


def _through(height, up):
    """Share of the sunlight that arrives, 0 in the shadow of the earth."""
    _, hits = _way(height, up)
    _, part, high = _along(height, up, 60)
    return np.exp(-(_layers(high)[2] * part[..., None]).sum(-2)) * ~hits[..., None]


def _bounces(height, up):
    """Light that has been scattered more than once, per unit of scattering air."""
    n = 8
    z = (np.arange(n) + 0.5) / n * 2 - 1
    turn = (np.arange(n) + 0.5) / n * np.pi
    z, turn = (a.ravel() for a in np.meshgrid(z, turn))
    second, onward = 0, 0
    side = np.sqrt(np.maximum(1 - up**2, 0))
    for zi, ti in zip(z, turn):
        view = np.full(height.shape, zi)
        toward = zi * up + np.sqrt(1 - zi * zi) * np.cos(ti) * side
        t, part, high = _along(height, view, 24)
        air, dust, lost = _layers(high)
        sun = np.clip(((GROUND + height[..., None]) * up[..., None] + t * toward[..., None]) / (GROUND + high), -1, 1)
        slice_through = np.exp(-lost * part[..., None])
        before = np.cumprod(np.concatenate([np.ones_like(slice_through[..., :1, :]), slice_through[..., :-1, :]], -2), -2)
        gain = before * (1 - slice_through) / np.maximum(lost, 1e-20) * (air + dust)
        second = second + (gain * _sunlit(high, sun)).sum(-2) / (4 * np.pi)
        onward = onward + gain.sum(-2)
        way, hits = _way(height, view)
        foot = np.clip(((GROUND + height) * up + way * toward) / GROUND, 0, 1)
        second = second + hits[..., None] * before[..., -1, :] * slice_through[..., -1, :] * 0.15 / np.pi * foot[..., None] * _sunlit(np.zeros_like(height), foot)
    return second / len(z) / (1 - onward / len(z))


def _sky(altitude: float, height: float):
    """Radiance for every direction of the table, and the light of the sun."""
    rise = (np.arange(ROWS) / (ROWS - 1)) ** 2 * np.pi / 2
    turn = (np.arange(COLUMNS) / (COLUMNS - 1)) ** 2 * np.pi
    rise, turn = np.meshgrid(rise, turn, indexing="ij")
    eye = np.full(rise.shape, height)
    up, a = np.sin(rise), np.radians(altitude)
    toward = up * np.sin(a) + np.cos(rise) * np.cos(a) * np.cos(turn)
    t, part, high = _along(eye, up, 60)
    air, dust, lost = _layers(high)
    sun = np.clip(((GROUND + height) * np.sin(a) + t * toward[..., None]) / (GROUND + high), -1, 1)
    slice_through = np.exp(-lost * part[..., None])
    before = np.cumprod(np.concatenate([np.ones_like(slice_through[..., :1, :]), slice_through[..., :-1, :]], -2), -2)
    # Dust throws most light onwards, a little back.
    lobe = lambda g: 3 / (8 * np.pi) * (1 - g * g) * (1 + toward**2) / ((2 + g * g) * (1 + g * g - 2 * g * toward) ** 1.5)
    of_air, of_dust = 3 / (16 * np.pi) * (1 + toward**2), 0.97 * lobe(0.72) + 0.03 * lobe(-0.3)
    light = (air * of_air[..., None, None] + dust * of_dust[..., None, None]) * _sunlit(high, sun) + (air + dust) * _more(high, sun)
    spectrum = (before * (1 - slice_through) / np.maximum(lost, 1e-20) * light).sum(-2)
    direct = _through(np.array([height]), np.array([np.sin(np.radians(max(altitude, 0.0)))]))[0]
    return spectrum * np.pi * SUNLIGHT, direct * SUNLIGHT


def make(target: Path = TARGET) -> Path:
    from .region import files

    global _dust, _sunlit, _more
    skies, suns = [], []
    for _dust, height in zip(DUST, EYE):
        _sunlit = _Table(_through, 64, 128)
        _more = _Table(_bounces, 24, 48)
        for altitude in SUN:
            sky, sun = _sky(altitude, height)
            skies.append(_colour(sky))
            suns.append(_colour(sun))
    skies, suns = np.array(skies), np.array(suns)
    # The camera is set to daylight: what sun and sky together light at noon is white.
    noon = len(SUN) + int(np.argmin(np.abs(SUN - 55)))  # at the sea
    white = suns[noon] * np.sin(np.radians(55)) + _shine(skies[noon])
    white = white / white[1] * _colour(SUNLIGHT)[1]
    skies, suns = np.maximum(skies / white, 0), np.maximum(suns / white, 0)
    # Every sky is stored as if it gave the light 1, so that dusk keeps its shades in short numbers.
    fill = np.array([_shine(sky) for sky in skies])
    packed = np.concatenate([skies / np.maximum(fill[:, None, None, 1:2], 1e-12), np.ones(skies.shape[:-1] + (1,))], -1)
    round_about = np.gradient((np.arange(COLUMNS) / (COLUMNS - 1)) ** 2)
    files.write(target, {
        "sky": packed.astype(np.float16),
        "sun": suns.astype(np.float32),
        "fill": fill.astype(np.float32),  # on flat ground, from the whole sky
        "rim": np.einsum("ijk,j->ik", skies[:, 4], round_about / round_about.sum()).astype(np.float32),  # all around the horizon
    }, {"altitude": SUN.tolist(), "dust": DUST.tolist(), "rows": ROWS, "columns": COLUMNS})
    return target


def _shine(sky: np.ndarray) -> np.ndarray:
    """Light that falls from the whole sky on flat ground."""
    edge = lambda n, whole: np.clip((np.arange(n + 1) - 0.5) / (n - 1), 0, 1) ** 2 * whole
    rise, turn = edge(ROWS, np.pi / 2), edge(COLUMNS, np.pi)
    weight = np.diff(np.sin(rise) ** 2)[:, None] * np.diff(turn)[None] / np.pi
    return (sky * weight[..., None]).sum((0, 1))
