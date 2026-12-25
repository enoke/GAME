"""The ground textures every scene shares. All are CC0 from Poly Haven.

Each one is stored with a neutral average colour. A scene then tints it with the
colour that its photographs and satellite image show for that kind of ground.
How the game lays them (their size, relief, companions) is listed in materials.json for ground.gdshader.
"""

from __future__ import annotations

import hashlib
import io
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import requests
from PIL import Image
from scipy import ndimage

from . import weathering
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
    tile: float  # metres covered by one repeat, as measured where the picture was taken
    albedo: tuple[float, float, float]  # used when a scene gives no better colour
    variety: float = 0.6  # how much of the photographed hue differences to keep
    texture: str = ""  # shares the pictures of another material
    relief: float = 0.02  # metres between the gaps and the tops
    gaps: float = 0.6  # how dark the gaps are
    alive: float = 0.0  # 1 for plants, which are dry in one place and lush in the next
    mate: str = ""  # another texture that lies in patches between it
    share: float = 0.0  # how much of the ground the patches take
    damp: float = 0.0  # how much of it stays dark and wet in low places
    laid: int = 0  # 1 for a pattern of slabs or stones, which must not be mixed up, 2 for concrete poured in fields


# The position in this list is the texture id in the control map.
MATERIALS = [
    Material("rock", "marble_cliff_02", "岩壁", 6.8, (0.105, 0.098, 0.090), variety=0.35, relief=0.10, gaps=0.9, mate="columns", share=0.42, damp=0.15),
    Material("grass", "withered_grass", "草地", 2.2, (0.070, 0.092, 0.032), variety=0.35, alive=1.0, relief=0.03, gaps=0.75, mate="moss", share=0.12),
    Material("moss", "aerial_grass_rock", "苔蘚", 11.0, (0.092, 0.105, 0.035), variety=0.5, alive=0.9, relief=0.03, gaps=0.4, mate="grass", share=0.45),
    Material("scree", "rocks_ground_01", "碎石坡", 2.6, (0.130, 0.120, 0.105), relief=0.07, gaps=0.85, mate="gravel", share=0.3),
    Material("gravel", "rock_ground_02", "礫石", 3.0, (0.115, 0.110, 0.102), relief=0.03, gaps=0.7, mate="cobbles", share=0.4, damp=0.45),
    Material("sand", "coast_sand_04", "沙", 3.9, (0.300, 0.240, 0.160), variety=0.35, relief=0.01, gaps=0.3, damp=0.3),
    Material("path", "rocky_trail", "步道", 2.2, (0.160, 0.145, 0.120), relief=0.02, gaps=0.6, mate="soil", share=0.3, damp=0.1),
    Material("soil", "dirt_floor", "泥土", 2.07, (0.095, 0.072, 0.048), relief=0.02, gaps=0.5, damp=0.3),
    Material("snow", "snow_02", "雪", 5.0, (0.800, 0.830, 0.870), relief=0.02, gaps=0.1),
    Material("forest", "forest_leaves_03", "林地", 2.3, (0.070, 0.058, 0.038), relief=0.03, gaps=0.8, mate="litter", share=0.5),
    Material("asphalt", "asphalt_pit_lane", "柏油", 2.0, (0.075, 0.075, 0.078), variety=0.2, relief=0.003, gaps=0.2),
    Material("paving", "precast_stone_paving", "鋪面", 2.24, (0.200, 0.185, 0.165), variety=0.4, relief=0.008, gaps=0.5, laid=1),
    Material("sett", "cobblestone_05", "石塊路", 2.4, (0.100, 0.095, 0.085), variety=0.3, relief=0.03, gaps=0.8, laid=1),
    Material("lawn", "", "草坪", 2.0, (0.068, 0.094, 0.030), variety=0.85, alive=0.5, relief=0.025, gaps=0.5),
    Material("paddy", "dirt_floor", "水田", 2.07, (0.070, 0.095, 0.030), texture="soil", alive=0.6, relief=0.04, gaps=0.6, damp=0.5),
]
# Textures that only lie in patches between the materials above.
MATES = [
    Material("columns", "marble_cliff_01", "裂岩", 4.3, (0.105, 0.098, 0.090), variety=0.3, relief=0.10, gaps=0.9),
    Material("cobbles", "ganges_river_pebbles", "卵石", 2.16, (0.115, 0.110, 0.102), variety=0.45, relief=0.05, gaps=0.85),
    Material("litter", "mud_forest", "落葉泥地", 2.35, (0.070, 0.058, 0.038), relief=0.03, gaps=0.6),
]
# Photographs from the air, for what one sees of a slope or a meadow from further away: outcrops, tufts, worn places.
AERIAL = [
    Material("hill", "aerial_rocks_04", "山坡", 80.0, (0.1, 0.1, 0.1)),
    Material("meadow", "rocky_terrain_02", "草原", 90.0, (0.1, 0.1, 0.1)),
    Material("cliff", "aerial_rocks_02", "山壁", 50.0, (0.1, 0.1, 0.1)),
]
# Textures for models. The keys are the surface names in mesh.py; surfaces without a texture are plain.
WALLS = [
    Material("stone", "granular_concrete", "石材", 2.4, (0.30, 0.27, 0.22), variety=0.3),
    Material("stone_blocks", "white_sandstone_blocks_02", "石塊牆", 3.0, (0.33, 0.29, 0.23), variety=0.4),
    Material("marble", "marble_01", "大理石", 3.0, (0.55, 0.50, 0.42), variety=0.3),
    Material("brick", "", "磚牆", 1.76, (0.24, 0.09, 0.05), texture="drawn by weathering.py"),
    Material("plaster", "painted_plaster_wall", "灰泥", 3.0, (0.45, 0.40, 0.33), variety=0.2),
    Material("concrete", "concrete_wall_008", "混凝土", 3.0, (0.30, 0.29, 0.27), variety=0.3),
    Material("roof_tiles", "clay_roof_tiles_02", "屋瓦", 2.5, (0.25, 0.09, 0.05), variety=0.3),
    Material("roof_metal", "corrugated_iron_02", "金屬屋面", 2.0, (0.20, 0.21, 0.21), variety=0.2),
    Material("wood", "dark_wooden_planks", "木板", 2.0, (0.12, 0.08, 0.05), variety=0.5),
    Material("asphalt", "asphalt_pit_lane", "柏油", 2.0, (0.075, 0.075, 0.078), variety=0.2),
    Material("rock", "dark_rock_02", "岩石", 6.0, (0.105, 0.098, 0.090)),
    Material("bark", "pine_bark", "樹皮", 1.5, (0.10, 0.075, 0.055), variety=0.6),
    Material("cobble", "cobblestone_05", "石板路", 2.0, (0.15, 0.14, 0.12), variety=0.4),
]
# For towns of East Asia: yards and pavements are concrete there, not slabs of stone.
TOWN = [
    Material("concrete", "concrete_floor_worn_001", "水泥地", 4.0, (0.200, 0.195, 0.185), variety=0.3, relief=0.004, gaps=0.2, laid=2),
    Material("sidewalk", "concrete_tiles_02", "人行道磚", 1.8, (0.220, 0.200, 0.185), variety=0.4, relief=0.004, gaps=0.4, laid=1),
]
# What footpaths, squares and parking places are laid with. The position in this list is the layer for walk.gdshader.
LAID = [
    Material("slabs", "concrete_tiles_02", "水泥方磚", 1.8, (0.220, 0.200, 0.185), variety=0.4),
    Material("pavers", "herringbone_pavement", "高壓磚", 2.0, (0.200, 0.180, 0.160), variety=0.4),
    Material("waves", "brick_pavement_03", "連鎖磚", 2.5, (0.200, 0.180, 0.160), variety=0.4),
    Material("pebbles", "pebble_cemented_floor", "洗石子", 1.56, (0.210, 0.200, 0.180), variety=0.8),
    Material("granite", "granite_tile_04", "花崗石板", 2.0, (0.240, 0.230, 0.215), variety=0.4),
    Material("turfstone", "interlocking_concrete_pavers", "植草磚", 1.8, (0.190, 0.180, 0.165), variety=0.4),
    Material("poured", "concrete_floor_worn_001", "水泥", 4.0, (0.210, 0.205, 0.190), variety=0.3),
    Material("tar", "asphalt_pit_lane", "柏油", 2.0, (0.095, 0.095, 0.095), variety=0.2),
    Material("setts", "cobblestone_05", "石塊", 2.4, (0.110, 0.105, 0.095), variety=0.3),
    Material("leaves", "forest_leaves_03", "落葉", 2.3, (0.070, 0.058, 0.038)),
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


LAYERS = IMPORT.replace('"texture"', '"2d_array_texture"').replace('CompressedTexture2D', 'CompressedTexture2DArray').split("compress/normal_map")[0] + """compress/lossy_quality=0.7
compress/hdr_compression=1
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
slices/horizontal=1
slices/vertical={count}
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


def _known(folder: Path) -> dict:
    """Which picture every texture in the folder was made from."""
    try:
        return {(m.get("folder", ""), m["key"]): (m["asset"], m.get("variety")) for m in json.loads((folder / "materials.json").read_text("utf-8"))}
    except (OSError, ValueError, KeyError):
        return {}


def _write(folder: Path, key: str, sheets: list[np.ndarray]) -> None:
    for name, sheet in zip(("alb_ht", "nrm_rgh"), sheets):
        target = folder / f"{key}_{name}.png"
        Image.fromarray(sheet, "RGBA").save(target, compress_level=4)
        target.with_name(target.name + ".import").write_text(IMPORT.format(name=f"{folder.name}/{target.name}"), "utf-8")


def pack(material: Material, folder: Path = FOLDER, side: int = 2048, known: dict = {}) -> None:
    fresh = known.get((folder.name, material.key), (material.asset, material.variety)) == (material.asset, material.variety)
    if material.texture or fresh and all((folder / f"{material.key}_{name}.png").exists() for name in ("alb_ht", "nrm_rgh")):
        return
    if not material.asset:  # drawn, not photographed
        from . import sward  # imports this module

        _write(folder, material.key, sward.sheets(side))
        return
    files = request_json("GET", f"https://api.polyhaven.com/files/{material.asset}")
    pick = lambda name: files[name]["2k"]["jpg"]
    diffuse, height = _image(pick("Diffuse"), "RGB", side), _image(pick("Displacement"), "L", side)
    normal, rough = _image(pick("nor_gl"), "RGB", side), _image(pick("Rough"), "L", side)
    low, high = np.percentile(height, [0.5, 99.5])
    height = np.clip((height - low) / max(high - low, 1e-3), 0.02, 1)
    if folder == FOLDER and "AO" in files:  # the third part of a normal follows from the other two, so its place is free
        normal[..., 2] = _image(pick("AO"), "L", side)
    _write(folder, material.key, [np.dstack([neutral(diffuse, material.variety), (height * 255).astype(np.uint8)]),
                                  (np.dstack([normal, np.clip(rough, 0.05, 1)]) * 255 + 0.5).astype(np.uint8)])


def pack_aerial(material: Material, folder: Path = FOLDER, side: int = 2048) -> None:
    """A slope seen from the air: plants and stones each with their own neutral colour, and in alpha how much of a place is stone.

    The normals keep what is smaller than about six metres. The shape of the land has the rest already. Blue holds how high a place rises above what is around it.
    """
    if all((folder / f"{material.key}_{name}.png").exists() for name in ("alb_ht", "nrm_rgh")):
        return
    files = request_json("GET", f"https://api.polyhaven.com/files/{material.asset}")
    pick = lambda name: files[name]["2k"]["jpg"]
    linear = to_linear(_image(pick("Diffuse"), "RGB", side))
    height, normal, rough = _image(pick("Displacement"), "L", side), _image(pick("nor_gl"), "RGB", side) * 2 - 1, _image(pick("Rough"), "L", side)
    smooth = lambda field, metres: ndimage.gaussian_filter(field, metres * side / material.tile, mode="wrap")
    # Leaves hold back blue light, stones do not.
    blue = smooth(linear[..., 2], 0.05) / np.maximum(smooth(linear[..., 1], 0.05), 1e-3)
    middle = np.median(blue)
    stone = np.clip((blue - middle - 0.16) / 0.25, 0, 1).astype(np.float32)
    stone = np.clip(smooth(ndimage.grey_closing(stone, 5, mode="wrap"), 0.05) * 1.3, 0, 1)
    colour = np.zeros_like(linear)
    for share in (stone, 1 - stone):
        mean = (linear * share[..., None]).sum((0, 1)) / share.sum()
        colour += share[..., None] * linear / mean * NEUTRAL
    slope = normal[..., :2] / np.maximum(normal[..., 2:], 0.25)
    slope = np.dstack([slope[..., i] - smooth(slope[..., i], 6.0) for i in (0, 1)])
    slope = slope / np.sqrt(1 + (slope**2).sum(2, keepdims=True))
    rise = height - smooth(height, 2.0)
    rise = np.clip(0.5 + rise / (6 * rise.std()), 0, 1)
    _write(folder, material.key, [np.dstack([encode(np.clip(colour, 0, 1)), np.round(stone * 255).astype(np.uint8)]),
                                  (np.dstack([slope * 0.5 + 0.5, rise, np.clip(rough, 0.05, 1)]) * 255 + 0.5).astype(np.uint8)])


def pack_fields(folder: Path = FOLDER, side: int = 1024) -> None:
    """How things are spread over a landscape: four fields of evenly spread numbers that repeat without a seam.

    Red and green: patches of all sizes, as moisture and plants have them. Blue: patches of about an eighth of the picture. Alpha: fine clumps.
    """
    target = folder / "fields.png"
    if target.exists():
        return
    rng = np.random.default_rng(7)
    sheets = [weathering.field(rng, side, 1.45), weathering.field(rng, side, 1.3, 2), weathering.field(rng, side, 1.0, 5, 10), weathering.field(rng, side, 0.9, 16)]
    Image.fromarray((np.dstack(sheets) * 255 + 0.5).astype(np.uint8), "RGBA").save(target)
    target.with_name(target.name + ".import").write_text(IMPORT.format(name=f"{folder.name}/{target.name}"), "utf-8")


def level(height: np.ndarray) -> np.ndarray:
    """A height without its wide waves: moss keeps to the low places, and would grow in the same spot of every tile."""
    height = height.astype(np.float32)
    return np.clip(height - ndimage.gaussian_filter(height, len(height) / 24, mode="wrap") + height.mean(), 0, 255).astype(np.uint8)


def pack_laid(folder: Path = FOLDER, side: int = 1024) -> None:
    """All of LAID below each other in two pictures, which the game reads as layers."""
    listing = [(m.asset, m.variety) for m in LAID]
    note = folder / "laid.json"
    if note.exists() and json.loads(note.read_text("utf-8")) == [list(m) for m in listing] and (folder / "laid_nrm_rgh.png").exists():
        return
    with TemporaryDirectory() as place, ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda m: pack(m, Path(place), side), LAID))
        for name in ("alb_ht", "nrm_rgh"):
            target = folder / f"laid_{name}.png"
            layers = [np.array(Image.open(Path(place) / f"{m.key}_{name}.png")) for m in LAID]
            for sheet in layers[:-1] if name == "alb_ht" else ():  # leaves do lie in heaps
                sheet[..., 3] = level(sheet[..., 3])
            Image.fromarray(np.concatenate(layers), "RGBA").save(target, compress_level=4)
            target.with_name(target.name + ".import").write_text(LAYERS.format(name=f"{folder.name}/{target.name}", count=len(LAID)), "utf-8")
    note.write_text(json.dumps(listing), "utf-8")


def install(log=print) -> None:
    FOLDER.mkdir(parents=True, exist_ok=True)
    WALL_FOLDER.mkdir(parents=True, exist_ok=True)
    known = _known(FOLDER)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda m: pack(m, known=known), MATERIALS + MATES + TOWN))
        list(pool.map(lambda m: pack(m, WALL_FOLDER, 1024, known), WALLS))
        list(pool.map(pack_aerial, AERIAL))
    pack_laid()
    pack_fields()
    weathering.install(WALL_FOLDER, IMPORT)
    if not (FOLDER / "turf.png").exists():
        from . import turf  # imports this module

        turf.install(log)
    listing = [{"folder": folder.name, **{k: v for k, v in asdict(m).items() if k != "albedo"}, "url": f"https://polyhaven.com/a/{m.asset}" if m.asset else "", "license": "CC0"}
               for folder, group in ((FOLDER, MATERIALS + MATES + TOWN + AERIAL), (WALL_FOLDER, WALLS)) for m in group]
    (FOLDER / "materials.json").write_text(json.dumps(listing, ensure_ascii=False, indent=2), "utf-8")
    log(f"{len(MATERIALS)} ground and {len(WALLS)} wall textures ready in {FOLDER.parent}")
