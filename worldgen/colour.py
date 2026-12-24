from __future__ import annotations

import numpy as np


def to_linear(srgb: np.ndarray) -> np.ndarray:
    srgb = np.asarray(srgb, np.float32)
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def to_srgb(linear: np.ndarray) -> np.ndarray:
    linear = np.clip(np.asarray(linear, np.float32), 0, None)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * np.power(linear, 1 / 2.4) - 0.055)


def luminance(linear: np.ndarray) -> np.ndarray:
    return np.asarray(linear) @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def encode(linear: np.ndarray) -> np.ndarray:
    return np.clip(to_srgb(linear) * 255 + 0.5, 0, 255).astype(np.uint8)
