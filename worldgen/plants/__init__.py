"""The plants every scene shares: pictures of twigs, bark, and grown models. Made once, by 'python -m worldgen plants'."""

from __future__ import annotations

import io
import json
import subprocess

import numpy as np
import requests
from PIL import Image

from ..colour import encode, luminance, to_linear
from ..config import ROOT, USER_AGENT
from ..sources.http import request_json
from . import growth, leaves

FOLDER = ROOT / "godot" / "assets" / "plants"
GODOT = ROOT / "tools" / "godot" / "Godot_v4.8-stable_win64_console.exe"
BARKS = {"rough": ("fir_tree_01", "bark_diff", (0.105, 0.080, 0.058)), "smooth": ("jacaranda_tree", "trunk_diff", (0.150, 0.132, 0.108))}
DETAILS = (1.0, 0.25)


def _bark(asset: str, part: str, colour) -> Image.Image:
    entry = request_json("GET", f"https://api.polyhaven.com/files/{asset}")[part]["1k"]["jpg"]
    reply = requests.get(entry["url"], headers={"User-Agent": USER_AGENT}, timeout=60)
    reply.raise_for_status()
    # Strong spots would repeat all the way up the trunk.
    data = to_linear(np.asarray(Image.open(io.BytesIO(reply.content)).convert("RGB").resize((leaves.SIDE,) * 2, Image.LANCZOS), np.float32) / 255)
    data = 0.5 + 0.5 * data / data.mean((0, 1))
    return Image.fromarray(encode(np.clip(data * np.array(colour), 0, 1)))


def _rings() -> Image.Image:
    """The pale stem of palms and bamboo, with a scar at every joint."""
    side, dice = leaves.SIDE, np.random.default_rng(5)
    grain = np.asarray(Image.fromarray(dice.normal(0, 1, (32, side)).astype(np.float32)).resize((side, side), Image.BICUBIC))
    joint = np.exp(-(((np.arange(side) % (side // 4)) - side // 8) / 5.0) ** 2)[:, None]
    level = 0.21 * (1 + 0.10 * grain) * (1 - 0.45 * joint)
    return Image.fromarray(encode(np.clip(level[..., None] * np.array([1.0, 0.98, 0.80]), 0, 1)))


def install(log=print) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / ".gdignore").touch()  # read by the game itself, not by the importer of the editor
    cards = leaves.make()
    strip = Image.new("RGBA", (leaves.SIDE, leaves.SIDE * len(cards)))
    for i, card in enumerate(cards):
        strip.paste(card, (0, i * leaves.SIDE))
    strip.save(FOLDER / "leaves.png")
    barks = [_bark(*BARKS["rough"]), _bark(*BARKS["smooth"]), _rings()]
    strip = Image.new("RGB", (leaves.SIDE, leaves.SIDE * len(barks)))
    for i, bark in enumerate(barks):
        strip.paste(bark, (0, i * leaves.SIDE))
    strip.save(FOLDER / "bark.png")
    models, listing = bytearray(), []
    for name, kind in growth.KINDS.items():
        entry = {"key": name, "height": kind.height, "solid": kind.solid, "radius": round(kind.trunk * kind.height, 3), "tuft": kind.form == "tuft", "models": []}
        for variant in range(growth.VARIANTS):
            for detail in DETAILS:
                arrays = growth.grow(name, variant, detail).arrays()
                entry["models"].append({"variant": variant, "detail": detail, "at": len(models), "corners": len(arrays[0]),
                                        "reach": round(float(np.abs(arrays[0][:, [0, 2]]).max()), 3), "top": round(float(arrays[0][:, 1].max()), 3)})
                models += b"".join(a.astype("<f4").tobytes() for a in arrays)
        listing.append(entry)
    (FOLDER / "models.bin").write_bytes(models)
    (FOLDER / "plants.json").write_text(json.dumps({"kinds": listing, "leaves": leaves.LAYERS, "side": leaves.SIDE}, indent=1), "utf-8")
    log(f"{len(listing)} kinds of plants, {len(models) / 1e6:.1f} MB of models")
    # The game takes the pictures that stand in for distant trees.
    done = subprocess.run([str(GODOT), "--path", str(ROOT / "godot"), "--", "--bake-plants"], capture_output=True, text=True, encoding="utf-8", timeout=180)
    wrong = [line for line in (done.stdout + done.stderr).splitlines() if "ERROR" in line or "FAIL" in line]
    if done.returncode or wrong:
        raise RuntimeError("baking failed: " + "; ".join(wrong[:5]))
    log("pictures of distant trees ready")
