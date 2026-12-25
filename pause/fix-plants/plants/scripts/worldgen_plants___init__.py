"""The plants every scene shares: pictures of twigs, bark, and grown models. Made once, by 'python -m worldgen plants'."""

from __future__ import annotations

import io
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from PIL import Image
from scipy import ndimage

from ..colour import encode, luminance, to_linear
from ..config import ROOT, USER_AGENT
from ..sources.http import request_json
from . import growth, leaves

FOLDER = ROOT / "godot" / "assets" / "plants"
GODOT = ROOT / "tools" / "godot" / "Godot_v4.8-stable_win64_console.exe"
# Scan of Poly Haven (CC0), average reflectance, how much of its contrast stays. Strong spots would repeat all the way up the trunk.
BARKS = {
    "hackberry": ("chinese_hackberry_bark", (0.112, 0.098, 0.078), 0.9), "smooth": ("chinese_hackberry_bark", (0.120, 0.106, 0.088), 0.7), "ringed": None,
    "camphor": ("japanese_camphor_bark", (0.105, 0.086, 0.064), 0.9), "cedar": ("japanese_cedar_bark", (0.115, 0.074, 0.052), 0.8), "pine": ("pine_bark", (0.125, 0.092, 0.068), 0.9),
    "sakura": ("sakura_bark", (0.080, 0.066, 0.056), 0.8), "maple": ("trident_maple_bark", (0.120, 0.102, 0.080), 0.8), "birch": None, "dead": None, "fir": ("bark_brown_02", (0.105, 0.088, 0.070), 0.8), "shaft": None,
}


def _scan(asset: str, part: str) -> np.ndarray:
    entry = request_json("GET", f"https://api.polyhaven.com/files/{asset}")[part]["1k"]
    reply = requests.get((entry.get("jpg") or entry["png"])["url"], headers={"User-Agent": USER_AGENT}, timeout=60)
    reply.raise_for_status()
    return np.asarray(Image.open(io.BytesIO(reply.content)).convert("RGB").resize((leaves.SIDE,) * 2, Image.LANCZOS), np.float32) / 255


def _seamless(rough: np.ndarray, across: float, along: float) -> np.ndarray:
    """Noise that repeats, with patches of the given size in pixels."""
    smooth = ndimage.gaussian_filter(rough, (along, across), mode="wrap")
    return smooth / smooth.std()


def _drawn(name: str) -> tuple[np.ndarray, np.ndarray]:
    """Colour and height of bark that no scan shows."""
    side, dice = leaves.SIDE, np.random.default_rng(5)
    noise = dice.normal(0, 1, (side, side))
    rows = np.arange(side)[:, None]
    if name == "ringed":  # the pale stem of palms and bamboo, with a scar at every joint
        joint = np.exp(-(((rows % (side // 4)) - side // 8) / 5.0) ** 2)
        fibre = _seamless(noise, 1.2, 40)
        spots = np.clip(_seamless(noise, 9, 14) - 0.8, 0, 1)
        height = 0.04 * fibre + 0.6 * joint
        level = 0.17 * (1 + 0.10 * fibre) * (1 - 0.40 * joint) * (1 + 0.5 * spots)
        return level[..., None] * np.array([1.0, 0.98, 0.80]), height
    if name == "shaft":
        fibre = _seamless(noise, 1.5, 60)
        return np.array([0.075, 0.125, 0.036]) * (1 + 0.08 * fibre + 0.10 * _seamless(noise[::-1], 40, 50))[..., None], 0.03 * fibre
    if name == "birch":  # white, with dark dashes across and black scars
        dash = np.clip(_seamless(noise, 16, 1.0) - 1.5, 0, 1)
        scar = np.clip(_seamless(noise.T, 20, 12) - 1.75, 0, 1) * 1.6
        cloud = _seamless(noise[::-1], 30, 40)
        white = np.array([0.46, 0.43, 0.38]) * (1 + 0.10 * cloud)[..., None]
        dark = np.clip(dash * 1.1 + scar, 0, 1)[..., None]
        return white * (1 - dark) + np.array([0.050, 0.043, 0.038]) * dark, -0.3 * dark[..., 0] + 0.05 * _seamless(noise, 30, 2)
    grain = _seamless(noise, 1.3, 60) + 0.6 * _seamless(noise[::-1], 5, 120)  # dead wood, silver, split along the grain
    split = np.clip(-grain - 1.6, 0, 1)
    return np.array([0.30, 0.285, 0.26]) * (1 + 0.13 * grain - 0.75 * split)[..., None], 0.12 * grain - split


def _bark(name: str) -> tuple[Image.Image, Image.Image]:
    """Colour, and direction (red, green) with hollows (blue)."""
    byte = lambda v: (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
    if BARKS[name] is None:
        colour, height = _drawn(name)
        dy, dx = (ndimage.sobel(height, axis, mode="wrap") for axis in (0, 1))
        turned = np.dstack([-dx, dy, np.ones_like(dx)])
        turned /= np.linalg.norm(turned, axis=2, keepdims=True)
        hollow = np.clip(1 + 0.8 * np.minimum(height - ndimage.gaussian_filter(height, 8, mode="wrap"), 0), 0, 1)
    else:
        asset, average, keep = BARKS[name]
        colour, normal, hollow = to_linear(_scan(asset, "Diffuse")), _scan(asset, "nor_gl"), _scan(asset, "AO")[..., 0]
        colour = 1 + keep * (colour / colour.mean((0, 1)) - 1)
        colour = colour * np.array(average)
        turned = normal * 2 - 1
    return Image.fromarray(encode(np.clip(colour, 0, 1))), Image.fromarray(np.dstack([byte(turned[..., 0] * 0.5 + 0.5), byte(turned[..., 1] * 0.5 + 0.5), byte(hollow)]))


def _strip(pictures: list[Image.Image], file: str) -> None:
    strip = Image.new(pictures[0].mode, (leaves.SIDE, leaves.SIDE * len(pictures)))
    for i, picture in enumerate(pictures):
        strip.paste(picture, (0, i * leaves.SIDE))
    strip.save(FOLDER / file)


# How leaves turn before they fall, against their green, and how cold the coldest month has to be for that.
AUTUMN = {"sweetgum": (4.2, 0.85, 0.7, 99), "cherry": (3.7, 1.05, 0.9, 99), "cypress": (2.5, 0.72, 0.8, 99), "larch": (4.4, 1.8, 0.9, 99), "birch": (5.0, 2.2, 0.9, 99), "linden": (4.6, 2.0, 0.9, 99), "broadleaf": (3.4, 1.25, 0.9, 3), "shrub": (2.6, 1.1, 0.9, -3)}


def install(log=print, pictures: bool = True) -> None:
    """Everything that is needed to show plants. Without pictures only the models are grown again."""
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / ".gdignore").touch()  # read by the game itself, not by the importer of the editor
    if pictures or not (FOLDER / "forms.png").exists():
        for i, sheet in enumerate(zip(*leaves.make())):
            _strip(list(sheet), ("leaves.png", "forms.png")[i])
        with ThreadPoolExecutor(4) as pool:
            for i, sheet in enumerate(zip(*pool.map(_bark, growth.BARK))):
                _strip(list(sheet), ("bark.png", "crust.png")[i])
        log(f"{len(leaves.LAYERS)} pictures of foliage, {len(growth.BARK)} of bark")
    listing, at = [], 0
    with open(FOLDER / "models.bin", "wb") as models:
        for name, kind in growth.KINDS.items():
            entry = {"key": name, "height": kind.height, "solid": kind.solid, "radius": round(kind.trunk * kind.height * (0.8 + 0.26 * kind.stems if kind.parts else 1), 3), "tuft": kind.form == "tuft", "models": [],
                     "leaf": [leaves.LAYERS.index(n) for n in (kind.leaf, kind.leaf + "+") if n in leaves.LAYERS], "autumn": AUTUMN.get(kind.leaf)}
            for variant in range(growth.VARIANTS):
                for level in range(growth.LEVELS):
                    arrays = growth.grow(name, variant, level).arrays()
                    entry["models"].append({"variant": variant, "level": level, "at": at, "corners": len(arrays[0])})
                    at += models.write(b"".join(a.astype("<f4").tobytes() for a in arrays))
            listing.append(entry)
    (FOLDER / "plants.json").write_text(json.dumps({"kinds": listing, "leaves": leaves.LAYERS, "bare": leaves.LAYERS.index("bare"), "side": leaves.SIDE}, indent=1), "utf-8")
    log(f"{len(listing)} kinds of plants grown")
    # The game packs it all into one file, and takes the pictures that stand in for distant trees.
    done = subprocess.run([str(GODOT), "--path", str(ROOT / "godot"), "--", "--bake-plants"], capture_output=True, text=True, encoding="utf-8", timeout=400)
    (FOLDER / "models.bin").unlink()  # large, and now part of library.res
    wrong = [line for line in (done.stdout + done.stderr).splitlines() if "ERROR" in line or "FAIL" in line]
    if done.returncode or wrong:
        raise RuntimeError("baking failed: " + "; ".join(wrong[:5]))
    log("pictures of distant trees ready")
