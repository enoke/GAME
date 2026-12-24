"""The ground textures every scene shares. All are CC0 from Poly Haven.

Each one is stored with a neutral average colour. A scene then tints it with the
colour that its photographs and satellite image show for that kind of ground.
"""

from __future__ import annotations

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np
import requests
from PIL import Image

from .colour import encode, luminance, to_linear
from .config import ROOT, USER_AGENT
from .sources.http import request_json

FOLDER = ROOT / "godot" / "assets" / "terrain"
NEUTRAL = 0.30
SIDE = 2048


@dataclass(frozen=True)
class Material:
    key: str
    asset: str
    label: str
    tile: float  # metres covered by one repeat
    albedo: tuple[float, float, float]  # used when a scene gives no better colour
    variety: float = 0.6  # how much of the photographed hue differences to keep


# The position in this list is the texture id in the control map.
MATERIALS = [
    Material("rock", "dark_rock_02", "岩壁", 9.0, (0.105, 0.098, 0.090)),
    Material("grass", "grass_ground", "草地", 4.0, (0.070, 0.092, 0.032)),
    Material("moss", "aerial_grass_rock", "苔蘚", 7.0, (0.092, 0.105, 0.035), variety=0.3),
    Material("scree", "rocks_ground_01", "碎石坡", 4.0, (0.130, 0.120, 0.105)),
    Material("gravel", "ganges_river_pebbles", "河床礫石", 3.0, (0.115, 0.110, 0.102)),
    Material("sand", "coast_sand_05", "沙", 4.0, (0.300, 0.240, 0.160)),
    Material("path", "rocky_trail", "步道", 3.0, (0.160, 0.145, 0.120)),
    Material("soil", "brown_mud_02", "泥土", 3.5, (0.095, 0.072, 0.048)),
    Material("snow", "snow_02", "雪", 5.0, (0.800, 0.830, 0.870)),
    Material("forest", "forest_ground_04", "林地", 3.5, (0.070, 0.058, 0.038)),
]
INDEX = {m.key: i for i, m in enumerate(MATERIALS)}

IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/terrain/{name}"

[params]

compress/mode=2
compress/high_quality=true
compress/normal_map=2
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
process/fix_alpha_border=false
process/premult_alpha=false
process/size_limit=0
detect_3d/compress_to=0
"""


def neutral(diffuse: np.ndarray, variety: float = 1.0) -> np.ndarray:
    """Give an sRGB 0-1 image a grey average while keeping its local contrast."""
    linear = to_linear(diffuse)
    linear = linear / linear.mean((0, 1)) * NEUTRAL
    grey = luminance(linear)[..., None]
    return encode(np.clip(grey + (linear - grey) * variety, 0, 1))


def _image(entry: dict, mode: str) -> np.ndarray:
    data = requests.get(entry["url"], headers={"User-Agent": USER_AGENT}, timeout=60).content
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        raise OSError(f"download damaged: {entry['url']}")
    image = Image.open(io.BytesIO(data)).convert(mode).resize((SIDE, SIDE), Image.LANCZOS)
    return np.asarray(image, np.float32) / 255


def pack(material: Material) -> None:
    targets = [FOLDER / f"{material.key}_alb_ht.png", FOLDER / f"{material.key}_nrm_rgh.png"]
    if all(t.exists() for t in targets):
        return
    files = request_json("GET", f"https://api.polyhaven.com/files/{material.asset}")
    pick = lambda name: files[name]["2k"]["jpg"]
    diffuse, height = _image(pick("Diffuse"), "RGB"), _image(pick("Displacement"), "L")
    normal, rough = _image(pick("nor_gl"), "RGB"), _image(pick("Rough"), "L")
    low, high = np.percentile(height, [0.5, 99.5])
    height = np.clip((height - low) / max(high - low, 1e-3), 0.02, 1)
    sheets = [np.dstack([neutral(diffuse, material.variety), (height * 255).astype(np.uint8)]),
              (np.dstack([normal, np.clip(rough, 0.05, 1)]) * 255 + 0.5).astype(np.uint8)]
    for target, sheet in zip(targets, sheets):
        Image.fromarray(sheet, "RGBA").save(target, compress_level=4)
        target.with_name(target.name + ".import").write_text(IMPORT.format(name=target.name), "utf-8")


def install(log=print) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(pack, MATERIALS))
    listing = [{"key": m.key, "label": m.label, "tile": m.tile, "asset": m.asset, "url": f"https://polyhaven.com/a/{m.asset}", "license": "CC0"} for m in MATERIALS]
    (FOLDER / "materials.json").write_text(json.dumps(listing, ensure_ascii=False, indent=2), "utf-8")
    log(f"{len(MATERIALS)} ground textures ready in {FOLDER}")
