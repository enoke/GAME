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
from pathlib import Path

import numpy as np
import requests
from PIL import Image

from .colour import encode, luminance, to_linear
from .config import ROOT, USER_AGENT
from .sources.http import request_json

FOLDER = ROOT / "godot" / "assets" / "terrain"
WALL_FOLDER = ROOT / "godot" / "assets" / "walls"
NEUTRAL = 0.30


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
    Material("asphalt", "asphalt_02", "柏油", 4.0, (0.075, 0.075, 0.078), variety=0.2),
    Material("paving", "precast_stone_paving", "鋪面", 3.0, (0.200, 0.185, 0.165), variety=0.4),
    Material("sett", "cobblestone_05", "石塊路", 2.0, (0.100, 0.095, 0.085), variety=0.3),
]
# Textures for models. The keys are the surface names in mesh.py; surfaces without a texture are plain.
WALLS = [
    Material("stone", "grey_plaster_02", "石材", 3.0, (0.30, 0.27, 0.22), variety=0.3),
    Material("stone_blocks", "white_sandstone_blocks_02", "石塊牆", 3.0, (0.33, 0.29, 0.23), variety=0.4),
    Material("marble", "marble_01", "大理石", 3.0, (0.55, 0.50, 0.42), variety=0.3),
    Material("brick", "castle_brick_02_red", "磚牆", 2.4, (0.24, 0.09, 0.05), variety=0.5),
    Material("plaster", "painted_plaster_wall", "灰泥", 3.0, (0.45, 0.40, 0.33), variety=0.2),
    Material("concrete", "concrete_wall_008", "混凝土", 3.0, (0.30, 0.29, 0.27), variety=0.3),
    Material("roof_tiles", "clay_roof_tiles_02", "屋瓦", 2.5, (0.25, 0.09, 0.05), variety=0.3),
    Material("roof_metal", "corrugated_iron_02", "金屬屋面", 2.0, (0.20, 0.21, 0.21), variety=0.2),
    Material("wood", "dark_wooden_planks", "木板", 2.0, (0.12, 0.08, 0.05), variety=0.5),
    Material("asphalt", "asphalt_02", "柏油", 4.0, (0.075, 0.075, 0.078), variety=0.2),
    Material("rock", "dark_rock_02", "岩石", 6.0, (0.105, 0.098, 0.090)),
    Material("bark", "pine_bark", "樹皮", 1.5, (0.10, 0.075, 0.055), variety=0.6),
    Material("cobble", "cobblestone_05", "石板路", 2.0, (0.15, 0.14, 0.12), variety=0.4),
]
# For towns of East Asia: yards and pavements are concrete there, not slabs of stone.
TOWN = [
    Material("concrete", "concrete_floor_worn_001", "水泥地", 4.0, (0.200, 0.195, 0.185), variety=0.3),
    Material("sidewalk", "concrete_tiles_02", "人行道磚", 1.8, (0.220, 0.200, 0.185), variety=0.4),
]
INDEX = {m.key: i for i, m in enumerate(MATERIALS)}

IMPORT = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://assets/{name}"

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


def _image(entry: dict, mode: str, side: int) -> np.ndarray:
    data = requests.get(entry["url"], headers={"User-Agent": USER_AGENT}, timeout=60).content
    if hashlib.md5(data).hexdigest() != entry["md5"]:
        raise OSError(f"download damaged: {entry['url']}")
    image = Image.open(io.BytesIO(data)).convert(mode).resize((side, side), Image.LANCZOS)
    return np.asarray(image, np.float32) / 255


def pack(material: Material, folder: Path = FOLDER, side: int = 2048) -> None:
    targets = [folder / f"{material.key}_alb_ht.png", folder / f"{material.key}_nrm_rgh.png"]
    if all(t.exists() for t in targets):
        return
    files = request_json("GET", f"https://api.polyhaven.com/files/{material.asset}")
    pick = lambda name: files[name]["2k"]["jpg"]
    diffuse, height = _image(pick("Diffuse"), "RGB", side), _image(pick("Displacement"), "L", side)
    normal, rough = _image(pick("nor_gl"), "RGB", side), _image(pick("Rough"), "L", side)
    low, high = np.percentile(height, [0.5, 99.5])
    height = np.clip((height - low) / max(high - low, 1e-3), 0.02, 1)
    sheets = [np.dstack([neutral(diffuse, material.variety), (height * 255).astype(np.uint8)]),
              (np.dstack([normal, np.clip(rough, 0.05, 1)]) * 255 + 0.5).astype(np.uint8)]
    for target, sheet in zip(targets, sheets):
        Image.fromarray(sheet, "RGBA").save(target, compress_level=4)
        target.with_name(target.name + ".import").write_text(IMPORT.format(name=f"{folder.name}/{target.name}"), "utf-8")


def install(log=print) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    WALL_FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(pack, MATERIALS + TOWN))
        list(pool.map(lambda m: pack(m, WALL_FOLDER, 1024), WALLS))
    listing = [{"key": m.key, "label": m.label, "tile": m.tile, "asset": m.asset, "url": f"https://polyhaven.com/a/{m.asset}", "license": "CC0"} for m in MATERIALS + TOWN + WALLS]
    (FOLDER / "materials.json").write_text(json.dumps(listing, ensure_ascii=False, indent=2), "utf-8")
    log(f"{len(MATERIALS)} ground and {len(WALLS)} wall textures ready in {FOLDER.parent}")
