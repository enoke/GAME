"""Sounds that are computed instead of recorded: falling water, a brook, wind. Each file is a loop without a seam."""

from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

from .config import ROOT

TARGET = ROOT / "godot" / "assets" / "sound"
RATE = 32000


def _noise(seconds: float, shape, seed: int) -> np.ndarray:
    """Random sound with a given strength per frequency. It repeats by itself, as it is built from whole waves."""
    n = int(seconds * RATE)
    dice = np.random.default_rng(seed)
    f = np.fft.rfftfreq(n, 1 / RATE)
    wave_sum = np.fft.irfft((dice.normal(size=len(f)) + 1j * dice.normal(size=len(f))) * shape(np.maximum(f, 1.0)), n)
    return wave_sum / wave_sum.std()


def _band(low: float, high: float, tilt: float = 0.0):
    return lambda f: (f / 1000) ** tilt / np.sqrt((1 + (low / f) ** 4) * (1 + (f / high) ** 4))


def _swell(seconds: float, speed: float, depth: float, seed: int) -> np.ndarray:
    return 1 + depth * _noise(seconds, _band(0.05, speed), seed)


def make(target: Path = TARGET) -> list[Path]:
    fall = (_noise(7, _band(35, 5200, -0.75), 1) * _swell(7, 1.2, 0.07, 2) + 0.8 * _noise(7, _band(25, 180, -0.3), 3) * _swell(7, 2.5, 0.16, 4)
            + 0.22 * _noise(7, _band(1800, 9000), 5) * np.maximum(_swell(7, 9, 0.4, 6), 0))
    # A brook is many small bubbles, each a short tone that rises.
    dice = np.random.default_rng(8)
    n = 9 * RATE
    brook = 0.10 * _noise(9, _band(300, 5000, -0.5), 9)
    for _ in range(1500):
        length = int(RATE * dice.uniform(0.012, 0.07))
        t = np.arange(length) / RATE
        tone = dice.uniform(380, 1500) * (1 + dice.uniform(0.5, 5) * t)
        drop = np.sin(2 * np.pi * np.cumsum(tone) / RATE) * np.exp(-t * dice.uniform(50, 160)) * np.minimum(t * 900, 1)
        np.add.at(brook, (dice.integers(0, n) + np.arange(length)) % n, drop * dice.exponential(0.32))
    wind = _noise(11, _band(60, 420, -0.6), 12) * np.maximum(_swell(11, 0.35, 0.42, 13), 0.1) + 0.12 * _noise(11, _band(500, 1600), 14) * np.maximum(_swell(11, 0.5, 0.8, 15), 0)
    target.mkdir(parents=True, exist_ok=True)
    done = []
    for name, sound in (("fall", fall), ("brook", brook), ("wind", wind)):
        sound = np.tanh(sound / (3.2 * sound.std())) * 0.9
        with wave.open(str(target / f"{name}.wav"), "wb") as handle:
            handle.setnchannels(1), handle.setsampwidth(2), handle.setframerate(RATE)
            handle.writeframes((sound * 32767).astype("<i2").tobytes())
        done.append(target / f"{name}.wav")
    return done
