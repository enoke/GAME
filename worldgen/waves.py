"""The patterns of water: wind waves, the swirls of a brook, foam and gusts, and water that falls. All repeat without seams.

Slopes come with their square, so that the game knows from the smaller copies of a picture how rough the water is between two pixels.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "water" / "water.land"
SIZE = 512
STEEPEST = 4.0  # a slope of 1 in the picture stands for this many times the usual slope
SQUARE = 8.0  # the same for the square of the slope
FALL_SIZE, FALL_WIDE, FALL_LONG = 1024, 16.0, 2.0  # the same numbers stand in fall.gdshader
MUCH, BRIGHT = 2.6, 1.3


def _field(power, dice) -> np.ndarray:
    """Random waves with the given power for every wave number (cycles per tile, east and south)."""
    n = np.fft.fftfreq(SIZE, 1 / SIZE)
    kx, ky = np.meshgrid(n, n)
    white = np.fft.fft2(dice.standard_normal((SIZE, SIZE)))
    field = np.fft.ifft2(white * np.sqrt(power(kx, ky))).real
    return (field - field.mean()) / field.std()


def _slopes(height: np.ndarray) -> np.ndarray:
    """East slope, south slope, their square and the height. The slope is 1 on average."""
    east = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    south = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2
    usual = np.sqrt((east**2 + south**2).mean())
    east, south = east / usual, south / usual
    return np.stack([east / STEEPEST / 2 + 0.5, south / STEEPEST / 2 + 0.5, (east**2 + south**2) / SQUARE, np.clip((height - height.mean()) / height.std() * 0.16 + 0.5, 0, 1)], -1)


def _steep(height: np.ndarray) -> np.ndarray:
    """The same waves with a usual slope of 1 per pixel."""
    east, south = np.gradient(np.pad(height, 1, mode="wrap"))
    return height / np.sqrt((east**2 + south**2).mean())


def wind(dice) -> np.ndarray:
    """Waves that run east: a train of long crests, crossed by shorter ones that keep less and less to its direction."""

    def train(middle: float, width: float, narrow: float, loose: float):
        def power(kx, ky):
            k = np.hypot(kx, ky) + 1e-9
            along = np.clip(kx / k, 0, 1)
            return np.exp(-((np.log(k / middle) / width) ** 2)) * (along**narrow + loose) * (k > 2.5) / k**4
        return _field(power, dice)

    long = np.exp(0.38 * train(9, 0.42, 9, 0.004))  # crests are sharper than troughs
    return _slopes(_steep(long) + 0.75 * _steep(train(21, 0.45, 3, 0.03)) + 0.5 * _steep(train(52, 0.45, 1.5, 0.12)) + 0.22 * _steep(train(110, 0.35, 1, 0.3)))


def stir(dice) -> np.ndarray:
    """The skin of running water: smooth lenses between sharp creases."""
    broad = _field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky * 1.3) / 5) ** 5.5), dice)
    fine = _field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky * 1.3) / 13) ** 5.5), dice)
    small = _field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky) / 40) ** 6.0), dice)
    crease = lambda f: np.sqrt(f**2 + 0.02)
    return _slopes(ndimage.gaussian_filter(crease(broad) * 0.55 + crease(fine) * 0.25 + small * 0.05, 0.8, mode="wrap"))


def patches(dice) -> np.ndarray:
    """Soft patches, streaks along the wind, the lace of old foam, and grains."""
    even = lambda a: np.argsort(np.argsort(a, axis=None), axis=None).reshape(a.shape) / a.size
    soft = even(_field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky) / 2.5) ** 3.4), dice))
    streaks = even(_field(lambda kx, ky: 1 / (1 + (np.hypot(kx * 5, ky) / 5) ** 3.2), dice))
    lace = np.zeros((SIZE, SIZE))
    at = np.stack(np.meshgrid(np.arange(SIZE), np.arange(SIZE), indexing="ij"), -1).reshape(-1, 2) / SIZE
    bend = np.stack([_field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky) / 6) ** 4), dice) for _ in range(2)], -1).reshape(-1, 2)
    for count, share in ((110, 0.5), (520, 0.3), (2400, 0.2)):  # the walls between bubbles of three sizes
        points = dice.random((count, 2))
        around = np.concatenate([points + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)])
        near, _ = cKDTree(around).query((at + bend * 0.012) % 1.0, k=2, workers=2)
        lace += share * np.exp(-(near[:, 1] - near[:, 0]) * np.sqrt(count) * 4.5).reshape(SIZE, SIZE)
    grains = even(_field(lambda kx, ky: 1 / (1 + (np.hypot(kx, ky) / 22) ** 3.0), dice))
    return np.stack([soft, streaks, even(lace), grains], -1)


def fall(dice) -> np.ndarray:
    """Falling water, FALL_WIDE metres across and FALL_LONG seconds long: how much there is, how bright, slow soft gusts, and streaks at the ledge.

    Water that leaves a ledge breaks up into clumps with pointed fronts, whose tails are torn off by the air. The
    fronts are lines at which time jumps back; a jagged noise bends them. Large ones carry smaller ones.
    """
    n = np.fft.fftfreq(FALL_SIZE, 1 / FALL_SIZE)
    kx, ky = np.meshgrid(n, n)

    def noise(wide: float, long: float, steep: float) -> np.ndarray:
        power = 1 / (1 + (kx * wide / FALL_WIDE) ** 2 + (ky * long / FALL_LONG) ** 2) ** steep
        field = np.fft.ifft2(np.fft.fft2(dice.standard_normal((FALL_SIZE, FALL_SIZE))) * np.sqrt(power)).real
        return (field - field.mean()) / field.std()

    seconds = (np.arange(FALL_SIZE) + 0.5)[:, None] / FALL_SIZE * FALL_LONG
    peaks = lambda f: 1 - np.sqrt(f**2 + 0.004)
    drift = noise(3.0, 0.5, 2.5) * 0.08

    def since_front(count: int, wide: float, reach: float) -> np.ndarray:
        """0 right behind a front, 1 where the next one comes."""
        long = FALL_LONG / count
        bend = peaks(noise(wide, long * 1.6, 2.2)) + 0.35 * peaks(noise(wide * 0.4, long * 0.8, 2.0))
        return ((bend * reach + drift - seconds) / long) % 1.0

    fronts = [since_front(*k) for k in ((4, 2.8, 0.30), (7, 1.25, 0.17), (15, 0.55, 0.075), (34, 0.24, 0.032))]
    tail = lambda k, fade: np.exp(-fronts[k] * fade) * np.clip(fronts[k] / 0.07, 0, 1)
    some = lambda wide, long: np.clip(0.5 + 0.4 * noise(wide, long, 2.5), 0, 1)
    big, middle, small = some(1.9, 0.5), some(0.8, 0.2), some(0.35, 0.09)
    soft, grain = noise(0.6, 0.10, 2.6), noise(0.10, 0.012, 1.8)
    much = 1.2 * tail(0, 2.8) * (0.4 + 1.2 * big) + tail(1, 2.6) * (0.25 + 1.4 * middle) + 0.45 * tail(2, 2.2) * (0.2 + 1.5 * small) + 0.14 * tail(3, 1.5)
    much *= 1 + 0.28 * soft + 0.07 * grain
    bright = 0.26 + 0.44 * tail(0, 1.9) + 0.42 * tail(1, 1.9) * (0.5 + middle) + 0.22 * tail(2, 1.8) * (0.4 + 1.2 * small) + 0.06 * tail(3, 1.2) + 0.09 * soft + 0.025 * grain
    even = lambda a: np.argsort(np.argsort(a, axis=None), axis=None).reshape(a.shape) / a.size
    return np.stack([much / MUCH, bright / BRIGHT, even(noise(4.5, 0.8, 1.8)), even(noise(0.22, 1.6, 1.3) + 0.5 * noise(1.5, 1.6, 2.0))], -1)


def make(target: Path = TARGET) -> Path:
    from .region import files

    dice = np.random.default_rng(5)
    files.write(target, {name: np.round(np.clip(picture(dice), 0, 1) * 255).astype(np.uint8) for name, picture in (("wind", wind), ("stir", stir), ("patches", patches), ("fall", fall))}, {"size": SIZE, "fall": FALL_SIZE})
    return target
