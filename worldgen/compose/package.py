"""Write the scene package that the Godot project loads."""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from ..config import BLEND_WIDTH, FAR_SIZE, FAR_SPACING, NEAR_SIZE, NEAR_SPACING, SCENES_DIR
from ..geo import Grid, LocalFrame
from ..sources import elevation
from ..sources.geocode import Place
from . import terrain

FORMAT_VERSION = 1
SEA_FLOOR = -12.0


def slug(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name.replace("ð", "d").replace("Þ", "Th").replace("þ", "th").replace("æ", "ae").replace("ø", "o"))
    plain = "".join(c for c in plain if not unicodedata.combining(c)).lower()
    return re.sub(r"[^\w.-]+", "_", plain).strip("_.") or "scene"


def build(place: Place, scenes_dir: Path = SCENES_DIR, log=print) -> Path:
    frame = LocalFrame(place.lat, place.lon)
    near_grid, far_grid = Grid(NEAR_SIZE, NEAR_SPACING), Grid(FAR_SIZE, FAR_SPACING)
    log(f"[1/3] elevation for {place.label} ({place.lat:.5f}, {place.lon:.5f})")
    data = elevation.fetch(frame)
    log(f"      {data.source}, datum shift {data.datum_shift:.1f} m, filled {data.filled:.1%}")

    log("[2/3] composing terrain")
    near = terrain.blend_edges(data.near, near_grid, data.far, far_grid, BLEND_WIDTH)
    spawn = terrain.find_spawn(near, near_grid)
    far = data.far.copy()
    # Copernicus stores open sea as exactly zero. Lower it so the water plane covers it.
    sea = float((data.far == 0).mean()) > 0.002
    if sea:
        near[near == 0] = SEA_FLOOR
        far[far == 0] = SEA_FLOOR

    log("[3/3] writing scene package")
    folder = scenes_dir / slug(place.name)
    folder.mkdir(parents=True, exist_ok=True)
    near.astype("<f4").tofile(folder / "near.r32")
    far.astype("<f4").tofile(folder / "far.r32")
    scene = {
        "version": FORMAT_VERSION,
        "name": place.name, "label": place.label, "kind": place.kind, "lat": place.lat, "lon": place.lon,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elevation": {"source": data.source, "resolution": data.resolution, "datum_shift": data.datum_shift, "filled": data.filled},
        "near": {"file": "near.r32", "size": NEAR_SIZE, "spacing": NEAR_SPACING, "min": float(near.min()), "max": float(near.max())},
        "far": {"file": "far.r32", "size": FAR_SIZE, "spacing": FAR_SPACING, "min": float(far.min()), "max": float(far.max())},
        "sea": sea,
        "spawn": spawn,
    }
    with open(folder / "credits.csv", "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, ["source", "license", "credit", "url"])
        writer.writeheader()
        writer.writerows(data.credits)
    write_preview(folder / "preview.png", near, near_grid, far, far_grid, spawn)
    # Written last: its presence means the package is complete.
    (folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2), "utf-8")
    return folder


def write_preview(path: Path, near: np.ndarray, near_grid: Grid, far: np.ndarray, far_grid: Grid, spawn: dict) -> None:
    def shade(height: np.ndarray, spacing: float) -> Image.Image:
        light = terrain.hillshade(height, spacing)
        t = (height - height.min()) / max(float(np.ptp(height)), 1)
        low, high = np.array([92, 120, 74]), np.array([225, 222, 214])
        colour = low + (high - low) * t[..., None]
        colour = np.where((height <= 0.3)[..., None], np.array([70, 104, 128]), colour)
        return Image.fromarray(np.clip(colour * (0.35 + 0.8 * light[..., None]), 0, 255).astype(np.uint8))

    left = shade(near, near_grid.spacing).resize((1024, 1024), Image.LANCZOS)
    right = shade(far, far_grid.spacing).resize((1024, 1024), Image.LANCZOS)
    for image, grid in ((left, near_grid), (right, far_grid)):
        draw, k = ImageDraw.Draw(image), 1024 / grid.size
        row, col = grid.index(0, 0)
        draw.ellipse([col * k - 6, row * k - 6, col * k + 6, row * k + 6], outline=(220, 40, 40), width=3)
        if grid is near_grid:
            row, col = grid.index(spawn["x"], spawn["y"])
            draw.ellipse([col * k - 5, row * k - 5, col * k + 5, row * k + 5], fill=(30, 90, 220))
    sheet = Image.new("RGB", (2064, 1024), "white")
    sheet.paste(left, (0, 0))
    sheet.paste(right, (1040, 0))
    sheet.save(path)
