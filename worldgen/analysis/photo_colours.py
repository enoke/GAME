"""Learn the local colours of grass, rock, soil and sky from photographs."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from ..colour import luminance, to_linear
from ..sources import photos as source
from . import vision

MOST = 90  # photos looked at
MEASURED = 40  # photos whose pixels are labelled
ALIKE = 0.965  # two photos closer than this show the same view
MIN_SHARE = 0.03


def in_season(month: int | None, lat: float) -> int:
    """0 for the green season, 1 when unknown, 2 otherwise."""
    if month is None or abs(lat) < 20:
        return 1 if month is None else 0
    green = range(5, 10) if lat > 0 else (11, 12, 1, 2, 3)
    return 0 if month in green else 2


def pick(found: list[dict], lat: float) -> list[dict]:
    ranked = sorted(found, key=lambda p: (in_season(p["month"], lat), p["distance"] if p["distance"] is not None else 1e6))
    return ranked[:MOST]


def measure(image: Image.Image, masks: dict[str, np.ndarray]) -> dict[str, dict]:
    """Median linear colour per group, ignoring burnt-out and black pixels."""
    pixels = to_linear(np.asarray(image.convert("RGB").resize((128, 128), Image.BOX), np.float32) / 255)
    usable = (pixels.max(2) < 0.95) & (pixels.max(2) > 0.012)
    result = {}
    for name, mask in masks.items():
        if name == "people":
            continue
        chosen = mask & (usable if name != "sky" else pixels.max(2) > 0.012)
        if mask.mean() >= MIN_SHARE and chosen.sum() > 80:
            result[name] = {"rgb": np.median(pixels[chosen], axis=0), "share": float(mask.mean())}
    if (stone := bare(pixels, masks) & usable).mean() >= 0.015:
        light = luminance(pixels)
        lit = stone & (light >= np.percentile(light[stone], 40))  # in the shade it is as blue as the sky
        result["stone"] = {"rgb": pixels[lit].mean(axis=0), "share": float(stone.mean())}
    return result


def bare(pixels: np.ndarray, masks: dict[str, np.ndarray]) -> np.ndarray:
    """Where a mountain shows its stone: neither green nor dry grass nor behind blue air."""
    red, blue = (pixels[..., c] / np.maximum(pixels[..., 1], 1e-4) for c in (0, 2))
    return (masks["mountain"] | masks["rock"] | masks["earth"]) & (red > 0.95) & (blue > 0.72) & (blue < 1.35)


def summarise(measured: list[dict[str, dict]]) -> dict[str, dict]:
    """The typical hue of each group over all photos, and how much the photos agree."""
    summary = {}
    for name in (*vision.GROUPS, "stone"):
        rows = [m[name]["rgb"] for m in measured if name in m]
        if name == "mountain":  # distant mountains take on the blue of the air
            rows = [r for r in rows if r[2] < 0.95 * r[1]]
        if len(rows) < 3:
            continue
        hue = np.log(np.maximum(rows, 1e-4))
        hue = hue[:, [0, 2]] - hue[:, [1]]  # red and blue relative to green
        middle = np.median(hue, axis=0)
        close = np.abs(hue - middle).max(1) < 0.6
        middle = np.median(hue[close], axis=0) if close.sum() >= 3 else middle
        summary[name] = {"red_green": float(np.exp(middle[0])), "blue_green": float(np.exp(middle[1])),
                         "photos": len(rows), "spread": float(np.abs(hue - middle).mean()),
                         "luminance": float(np.median([luminance(r) for r in rows]))}
    return summary


def colourless(image: Image.Image) -> bool:
    """Black and white, or graded so strongly that only one hue is left."""
    small = np.asarray(image.resize((48, 48), Image.BOX), np.float32) / 255
    chroma = small.max(2) - small.min(2)
    return float(np.percentile(chroma, 90)) < 0.07


def analyse(found: list[dict], lat: float, log=print) -> dict:
    """Download, sort and measure. Every photo keeps its verdict for the report."""
    chosen = pick(found, lat)
    with ThreadPoolExecutor(4) as pool:
        paths = list(pool.map(source.download, chosen))
        pairs = [(p, path) for p, path in zip(chosen, paths) if path]
        images = list(pool.map(lambda pair: Image.open(pair[1]).convert("RGB"), pairs))
    subjects, vectors = vision.classify(images)
    keep = []
    for i, ((photo, path), (subject, score)) in enumerate(zip(pairs, subjects)):
        photo.update(subject=subject, score=round(score, 3), file=str(path), used=False, reason="")
        if not vision.SUBJECTS[subject][1]:
            photo["reason"] = subject
        elif colourless(images[i]):
            photo["reason"] = "黑白或色調太單一"
        elif any(float(vectors[i] @ vectors[k]) > ALIKE for k in keep):
            photo["reason"] = "和另一張幾乎相同"
        elif len(keep) >= MEASURED:
            photo["reason"] = "已有足夠照片"
        else:
            keep.append(i)
    measured, seen = [], {}
    with ThreadPoolExecutor(3) as pool:
        for i, masks in zip(keep, pool.map(lambda k: vision.segment(images[k]), keep)):
            photo = pairs[i][0]
            if masks["people"].mean() > 0.2:
                photo["reason"] = "人物"
                continue
            colours = measure(images[i], masks)
            photo.update(used=True, groups={k: [round(float(c), 4) for c in v["rgb"]] for k, v in colours.items()})
            measured.append(colours)
            for name, mask in masks.items():
                seen[name] = seen.get(name, 0.0) + float(mask.mean())
    log(f"      photos: {len(found)} found, {len(pairs)} looked at, {len(measured)} used")
    return {"found": len(found), "looked_at": len(pairs), "used": len(measured), "photos": [p for p, _ in pairs], "colours": summarise(measured),
            "seen": {name: round(total / len(measured), 4) for name, total in seen.items()}}
