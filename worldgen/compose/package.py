"""Write the scene package that the Godot project loads."""

from __future__ import annotations

import csv
import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import shapely
from PIL import Image, ImageDraw
from scipy import ndimage

from ..colour import encode
from ..config import BLEND_WIDTH, FAR_SIZE, FAR_SPACING, NEAR_SIZE, NEAR_SPACING, SCENES_DIR
from .. import landmarks
from ..geo import Grid, LocalFrame
from ..materials import MATERIALS
from ..sources import elevation, landcover, osm, photos, species
from ..sources.geocode import Place
from . import bare_earth, bridges, buildings, drainage, falls, ground, guess, lakes, planting, report, terrain, water

FORMAT_VERSION = 1
SEA_FLOOR = -12.0


def slug(name: str) -> str:
    plain = unicodedata.normalize("NFKD", name.replace("ð", "d").replace("Þ", "Th").replace("þ", "th").replace("æ", "ae").replace("ø", "o"))
    plain = "".join(c for c in plain if not unicodedata.combining(c)).lower()
    return re.sub(r"[^\w.-]+", "_", plain).strip("_.") or "scene"


def gather(place: Place, frame: LocalFrame, near_grid: Grid, far_grid: Grid, log) -> tuple[dict, dict]:
    """Ask every source at the same time. A source that fails is left out and its error is kept."""
    def look_at_photos():
        from ..analysis import photo_colours  # loads the vision models

        return photo_colours.analyse(photos.search(frame, place.aliases, log=log), place.lat, log)

    jobs = {
        "elevation": lambda: elevation.fetch(frame, log),
        "cover": lambda: landcover.classes(frame, near_grid), "far_cover": lambda: landcover.classes(frame, far_grid),
        "satellite": lambda: landcover.reflectance(frame, near_grid), "far_satellite": lambda: landcover.reflectance(frame, far_grid),
        "map": lambda: osm.fetch(frame, near_grid.half), "plants": lambda: species.fetch(frame), "photos": look_at_photos,
    }
    found, failed = {}, {}
    with ThreadPoolExecutor(len(jobs)) as pool:
        waiting = {pool.submit(job): name for name, job in jobs.items()}
        for job in as_completed(waiting):
            name = waiting[job]
            try:
                found[name] = job.result()
            except Exception as error:
                if name == "elevation":
                    raise
                failed[name] = f"{type(error).__name__}: {error}"
                log(f"      {name} not available: {error}")
    return found, failed


def fill_in(found: dict, near: np.ndarray, near_grid: Grid, far: np.ndarray, far_grid: Grid, lat: float) -> dict:
    """Replace what could not be fetched. Photographs say what is there, the shape of the land says where."""
    origin = {}
    seen = found.get("photos") or {}
    share, basis = guess.shares(seen, lat)
    basis = "照片推估" if basis == "photos" else "氣候帶預設"
    for name, height, grid in (("cover", near, near_grid), ("far_cover", far, far_grid)):
        if name not in found:
            found[name] = guess.cover(height, grid, lat, share)
            origin[name] = basis
    for name, grid in (("satellite", near_grid), ("far_satellite", far_grid)):
        if name not in found:
            found[name] = np.full((grid.size, grid.size, 4), np.nan, np.float32)
            origin[name] = basis
    if "map" not in found:
        green = ground.vegetation_index(found["satellite"])
        dry = np.isfinite(green).any() and float(np.nanmedian(green)) < 0.15
        wet = seen.get("seen", {}).get("water", 0) > 0.03 or any(p.get("used") and p["subject"] == "瀑布" for p in seen.get("photos", []))
        found["map"] = drainage.streams(near, near_grid, far, far_grid) if wet or not dry else []
        origin["map"] = "河道由地形推算，沒有步道與建物" if found["map"] else "無"
    return origin


def build(place: Place, scenes_dir: Path = SCENES_DIR, log=print) -> Path:
    frame = LocalFrame(place.lat, place.lon)
    near_grid, far_grid = Grid(NEAR_SIZE, NEAR_SPACING), Grid(FAR_SIZE, FAR_SPACING)
    log(f"[1/4] downloading data and photos for {place.label} ({place.lat:.5f}, {place.lon:.5f})")
    found, failed = gather(place, frame, near_grid, far_grid, log)
    data = found["elevation"]
    log(f"      {data.source}, datum shift {data.datum_shift:.1f} m, filled {data.filled:.1%}")

    famous = landmarks.inside(frame, near_grid.half)
    for landmark in famous:
        if hasattr(landmark, "amend"):
            landmark.amend(found.get("map", []))

    log("[2/4] composing terrain")
    if data.resolution >= 30 and "cover" in found:
        data.near = bare_earth.bare_ground(data.near, near_grid, found["cover"], found.get("map", ()))
    # Lakes are recognised by their level surface, so look before relief is added; dig before the seam is closed.
    waters = lakes.find(data.near, near_grid, found.get("cover"), data.far, far_grid, found.get("far_cover"), found.get("map", ()),
                        found.get("satellite"), found.get("far_satellite"), place.name if "water" in place.kind else "")
    still = data.far == 0
    for lake in waters:
        still |= lake["far"]
    far = lakes.carve(terrain.settle(data.far, far_grid, data.near, near_grid, still), far_grid, waters)
    near = lakes.carve(terrain.roughen(data.near, near_grid, data.resolution, ground.bareness(found.get("satellite"))), near_grid, waters)
    # Copernicus stores open sea as exactly zero. Lower it so the water plane covers it, before the seam is closed.
    sea = float((data.far == 0).mean()) > 0.002
    if sea:
        near[data.near == 0] = SEA_FLOOR
        far[data.far == 0] = SEA_FLOOR
    near = terrain.blend_edges(near, near_grid, far, far_grid, BLEND_WIDTH)

    log("[3/4] composing the ground")
    origin = fill_in(found, near, near_grid, far, far_grid, place.lat)
    found["cover"] = ground.doubtful_woods(found["cover"], near, near_grid)
    wet = np.zeros(near.shape, bool)
    for lake in waters:
        found["cover"][lake["near"]] = landcover.WATER
        found["far_cover"][lake["far"]] = landcover.WATER
        wet |= lake["near"]
    near, running = run_water(found["map"], near, near_grid, far, far_grid, wet, data.resolution, log)
    if running:
        wet |= running["wet"]
    near = terrain.lay_paths(near, near_grid, found["map"], wet)
    for landmark in famous:
        if hasattr(landmark, "site"):
            before = near
            near = terrain.level_sites(near, near_grid, landmark.site(frame, lambda x, y: terrain.sample(before, near_grid, x, y), found["map"]))
    houses = buildings.outlines(found["map"], near_grid.half, lambda f: any(m.replaces(f) for m in famous))
    built = build_landmarks(famous, frame, near, near_grid, found["map"], log)
    # Nobody should start inside a building or a landmark, under a bridge or in a closed yard.
    blocked = buildings.mask(houses, near_grid) | buildings.cover(bridges.spans(found["map"], near_grid.half), near_grid)
    for model in built.values():
        blocked |= buildings.obstacles(model, near, near_grid)
    walled = blocked | wet
    blocked = terrain.enclosed(walled, near, near_grid)
    wet_level = np.where(near <= SEA_FLOOR, 0.0, -np.inf) if sea else np.full(near.shape, -np.inf)
    for lake in waters:
        wet_level[lake["near"]] = lake["level"]
    if running:
        wet_level = np.where(running["wet"], running["level"], wet_level)
    views = [m.VIEW for m in built if hasattr(m, "VIEW")]
    spawn = terrain.view_spawn(near, near_grid, *(frame.to_local(*p) for p in views[0]), blocked) if views else None
    spawn = spawn or lakes.shore_spawn(near, near_grid, far, far_grid, waters, found["map"], blocked) or terrain.find_spawn(near, near_grid, found["map"], blocked)
    seen = found.get("photos")
    reflect = ground.hide_buildings(ground.clear_haze(found["satellite"], found["cover"]), near_grid, found["map"])
    # The colour of water is not that of its bed, and it reaches a few metres over the shore.
    reflect = np.where(ndimage.binary_dilation(found["cover"] == landcover.WATER, iterations=6)[..., None], np.nan, reflect)
    share = ground.weights(near, near_grid, found["cover"], reflect, found["map"], data.resolution)
    table = ground.palette(share, reflect, (seen or {}).get("colours", {}))
    distant = ground.backdrop(far, far_grid, found["far_cover"], found["far_satellite"], table)
    table = ground.under_trees(table)
    local = ground.colours(share, reflect, table)
    if running:
        local = local * moisten(running, near_grid)[..., None]

    log("[4/4] writing scene package")
    folder = scenes_dir / slug(place.name)
    folder.mkdir(parents=True, exist_ok=True)
    near.astype("<f4").tofile(folder / "near.r32")
    shown = lakes.export(folder, waters, near, near_grid, far, far_grid)
    canopy = float(np.median((near - terrain.sample(data.far, far_grid, *np.meshgrid(near_grid.x(), near_grid.y())))[400:-400:30, 400:-400:30]))
    far = terrain.tuck_under(far, far_grid, near, near_grid)
    far.astype("<f4").tofile(folder / "far.r32")
    ground.control_map(share).astype("<u4").tofile(folder / "control.u32")
    Image.fromarray(ground.tint(local, share, table, near_grid), "RGBA").save(folder / "tint.png", compress_level=3)
    Image.fromarray(distant).save(folder / "far_colour.png", compress_level=3)
    flowing = write_water(folder, running, near, near_grid, log) if running else None
    if flowing:
        flowing["colour"] = water.tone((seen or {}).get("colours", {}))
    models = write_models(folder, frame, near, near_grid, found["map"], houses, built, wet_level, log)
    (folder / "features.json").write_text(json.dumps(found["map"], ensure_ascii=False), "utf-8")
    trees = planting.scatter(near, near_grid, share, found["cover"], found["satellite"], found["map"], walled, place.lat, chosen_trees(famous, frame, found["map"], log))
    woods = planting.write(folder / "trees.bin", planting.tiles(trees, near_grid.half))
    log(f"      {len(trees['x']):,} trees")

    plants = found.get("plants")
    used = (seen or {}).get("used", 0)
    evidence = {
        "地形": f"{data.source}（精度約 {data.resolution:g} 公尺）", "地表分類": origin.get("cover", "ESA WorldCover 10 公尺"),
        "顏色": origin.get("satellite", "Sentinel-2 衛星影像") + (f"，{used} 張照片" if used else "，沒有照片"),
        "河流、步道與建物": origin.get("map", f"OpenStreetMap，{len(found['map'])} 項"),
        "植物": f"GBIF，{plants['records']:,} 筆紀錄" if plants else "無",
    }
    materials = [{**m, "factor": ground.albedo_factor(m["rgb"]), "tile": MATERIALS[i].tile} for i, m in enumerate(table)]
    scene = {
        "version": FORMAT_VERSION,
        "name": place.name, "label": place.label, "kind": place.kind, "lat": place.lat, "lon": place.lon,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elevation": {"source": data.source, "resolution": data.resolution, "datum_shift": data.datum_shift, "filled": data.filled, "above_backdrop": canopy},
        "near": {"file": "near.r32", "size": NEAR_SIZE, "spacing": NEAR_SPACING, "min": float(near.min()), "max": float(near.max())},
        "far": {"file": "far.r32", "size": FAR_SIZE, "spacing": FAR_SPACING, "min": float(far.min()), "max": float(far.max())},
        "sea": sea,
        "spawn": spawn,
        "ground": {"control": "control.u32", "tint": "tint.png", "far_colour": "far_colour.png", "materials": materials},
        "models": models, "lakes": shown, "woods": {"file": "trees.bin", "tiles": woods}, "features": "features.json", "plants": (plants or {}).get("plants", []),
        "photos": {"used": used, "colours": (seen or {}).get("colours", {}), "seen": (seen or {}).get("seen", {})},
        "evidence": evidence, "missing": failed,
    }
    if flowing:
        scene["water"] = flowing
    write_credits(folder / "credits.csv", data.credits, origin, plants, seen, famous)
    write_preview(folder / "preview.png", near, near_grid, far, far_grid, spawn)
    report.write(folder / "report.html", scene, seen, plants, ground_picture(near, near_grid, share, local))
    # Written last: its presence means the package is complete.
    (folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2), "utf-8")
    return folder


def run_water(features: list[dict], near: np.ndarray, grid: Grid, far: np.ndarray, far_grid: Grid, still: np.ndarray, resolution: float, log) -> tuple[np.ndarray, dict | None]:
    """Cut the beds of rivers and brooks and raise the walls of waterfalls. still: lakes, which have been dug already."""
    def height(x, y):  # rivers come from beyond the detailed ground
        inside = np.maximum(np.abs(x), np.abs(y)) < grid.half - 4
        return np.where(inside, terrain.sample(near, grid, x, y), terrain.sample(far, far_grid, x, y))

    try:
        whole = water.plan(features, height, fall=True)
    except Exception as error:
        log(f"      running water left out: {type(error).__name__}: {error}")
        return near, None
    whole["still"] = []
    whole["wide"] = [s for s in whole["wide"] if not (still.any() and _share(s, still, grid) > 0.5)]
    local = water.Local(whole, grid)
    if not local.lines and not local.wide:
        return near, None
    fresh, level, wet = water.apply(local, near, grid, None, cut=resolution > 5)
    # The seam to the distant ground stays as it is, and so do the lakes.
    row = np.minimum(np.arange(grid.size), np.arange(grid.size)[::-1])
    edge = np.clip(np.minimum(row[:, None], row[None]) * grid.spacing / 40.0, 0, 1)
    keep = ndimage.binary_dilation(still, iterations=2) if still.any() else still
    fresh = np.where(keep, near, near + (fresh - near) * edge).astype(near.dtype)
    wet = wet & ~keep & (level > fresh + 0.03)
    if local.falls:
        log("      waterfalls: " + ", ".join(f"{f['name'] or '?'} {f['top'] - f['foot']:.0f} m" for f in local.falls[:6]))
    return fresh, {"local": local, "level": np.where(wet, level, water.DRY).astype(np.float32), "wet": wet}


def _share(shape, mask: np.ndarray, grid: Grid) -> float:
    inside = water._mask(shape, grid)
    return float(mask[inside].mean()) if inside.any() else 0.0


def moisten(running: dict, grid: Grid) -> np.ndarray:
    """Wet stones are darker: along the water and where a waterfall throws its spray."""
    away = ndimage.distance_transform_edt(~running["wet"]) * grid.spacing if running["wet"].any() else np.full(running["wet"].shape, 1e3)
    damp = 0.38 * np.exp(-((away / 4.0) ** 2))
    x, y = grid.x(), grid.y()
    for fall in running["local"].falls:
        drop = fall["top"] - fall["foot"]
        middle = np.array([fall["x"], fall["y"]]) + np.array(fall["ahead"]) * 0.3 * drop
        damp = np.maximum(damp, 0.42 * np.exp(-((np.hypot(x[None] - middle[0], y[:, None] - middle[1]) / (0.75 * drop + 6)) ** 2)))
    return (1 - damp).astype(np.float32)


def write_water(folder: Path, running: dict, near: np.ndarray, grid: Grid, log) -> dict:
    """Sheets of water, curtains of the waterfalls, the level to wade in and the courses that can be heard."""
    from ..region import files

    local, level, wet = running["local"], running["level"], running["wet"]
    everything = (slice(0, grid.size),) * 2
    sections, notes = {}, []
    if (sheet := water.surface(local, level, wet, None, grid, everything, near)):
        sections |= {f"water.{k}": v for k, v in sheet.items()}
    if local.falls and (curtains := falls.sheets(local.falls, lambda x, y: terrain.sample(near, grid, x, y), shapely.union_all(local.wide) if local.wide else None)):
        sections |= {f"fall.{k}": v for k, v in curtains[0].items()}
        notes = curtains[1]
    n = grid.size // 4
    sections["level"] = level.reshape(n, 4, n, 4).max((1, 3)).astype("<f4")
    places = []
    for course in local.lines:
        path, top = course["path"][::2], course["level"][::2]
        fall = np.clip(-np.gradient(top) / 20 / 0.12, 0, 1) if len(top) > 1 else np.zeros(len(top))
        inside = (np.abs(path) < grid.half).all(1)
        places.append(np.column_stack([path[:, 0], top, -path[:, 1], np.clip(0.25 + fall, 0, 1), fall * 0, fall * 0])[inside])
    if places and sum(map(len, places)):
        sections["course"] = np.concatenate(places).astype("<f4")
    files.write(folder / "water.land", sections, {"kind": "water"})
    return {"file": "water.land", "falls": notes}


def build_landmarks(famous: list, frame: LocalFrame, near: np.ndarray, grid: Grid, features: list[dict], log) -> dict:
    """The model of every landmark. One that fails is left out."""
    built = {}
    for landmark in famous:
        try:
            built[landmark] = landmark.build(frame, lambda x, y: terrain.sample(near, grid, x, y), features)
        except Exception as error:
            log(f"      landmark {landmark.NAME} failed: {type(error).__name__}: {error}")
    return built


def refresh(name: str, only: str = "", scenes_dir: Path = SCENES_DIR, log=print) -> None:
    """Build the models of a finished package again, without downloading or shaping the ground. For work on a landmark."""
    folder = scenes_dir / name
    scene = json.loads((folder / "scene.json").read_text("utf-8"))
    features = json.loads((folder / "features.json").read_text("utf-8"))
    frame, grid = LocalFrame(scene["lat"], scene["lon"]), Grid(scene["near"]["size"], scene["near"]["spacing"])
    near = np.fromfile(folder / "near.r32", "<f4").reshape(grid.size, grid.size)
    famous = landmarks.inside(frame, grid.half)
    for landmark in famous:
        if hasattr(landmark, "amend"):
            landmark.amend(features)
        if hasattr(landmark, "site"):
            landmark.site(frame, lambda x, y: terrain.sample(near, grid, x, y), features)  # replaces() may rely on it
    chosen = [m for m in famous if not only or m.__name__.rsplit(".", 1)[-1] == only]
    houses = buildings.outlines(features, grid.half, lambda f: any(m.replaces(f) for m in famous))
    fresh = write_models(folder, frame, near, grid, features, houses, build_landmarks(chosen, frame, near, grid, features, log), None, log)
    # Another run may have changed the list in the meantime, so read it again.
    scene = json.loads((folder / "scene.json").read_text("utf-8"))
    names = {m["name"] for m in fresh}
    scene["models"] = [m for m in scene["models"] if m["name"] not in names] + fresh
    (folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2), "utf-8")


def chosen_trees(famous: list, frame: LocalFrame, features: list[dict], log) -> list[dict]:
    """Trees that landmarks ask for by name."""
    result = []
    for landmark in famous:
        if hasattr(landmark, "trees"):
            try:
                result += [{"species": t["species"], "x": round(float(t["x"]), 2), "y": round(float(t["y"]), 2), "height": round(float(t["height"]), 1)} for t in landmark.trees(frame, features)]
            except Exception as error:
                log(f"      trees of {landmark.NAME} failed: {type(error).__name__}: {error}")
    return result


def write_models(folder: Path, frame: LocalFrame, near: np.ndarray, grid: Grid, features: list[dict], houses: list, built: dict, wet_level: np.ndarray | None, log) -> list[dict]:
    """Save ordinary buildings, bridges and landmarks as models. Without wet_level the bridges are left as they are."""
    ground_at = lambda x, y: terrain.sample(near, grid, x, y)
    target = folder / "models"
    target.mkdir(exist_ok=True)
    models = []
    if houses:
        city = buildings.build(houses, near, grid)
        if city.triangles:
            city.write(target / "buildings.glb")
            models.append({"name": "建物", "file": "models/buildings.glb", "count": len(houses), "triangles": city.triangles})
            log(f"      {len(houses)} buildings, {city.triangles:,} triangles")
    def water(x, y):
        row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
        return wet_level[row, col]

    decks, count = bridges.build(features if wet_level is not None else [], near, grid, water, lambda f: any(m.replaces(f) for m in built))
    if decks.triangles:
        decks.write(target / "bridges.glb")
        models.append({"name": "橋", "file": "models/bridges.glb", "count": count, "triangles": decks.triangles})
        log(f"      {count} bridges, {decks.triangles:,} triangles")
    for landmark, model in built.items():
        key = landmark.__name__.rsplit(".", 1)[-1]
        if not model.triangles:  # it only corrects the map
            continue
        try:
            model.write(target / f"{key}.glb")
            entry = {"name": landmark.NAME, "file": f"models/{key}.glb", "triangles": model.triangles, "floodlight": getattr(landmark, "FLOODLIGHT", 0.0)}
            if hasattr(landmark, "build_far"):
                landmark.build_far(frame, ground_at, features).write(target / f"{key}_far.glb")
                entry |= {"far": f"models/{key}_far.glb", "switch": getattr(landmark, "SWITCH", 900.0)}
        except Exception as error:
            log(f"      landmark {landmark.NAME} failed: {type(error).__name__}: {error}")
            continue
        models.append(entry)
        log(f"      {landmark.NAME}, {model.triangles:,} triangles")
    return models


def write_credits(path: Path, rows: list[dict], origin: dict, plants: dict | None, seen: dict | None, famous: list = ()) -> None:
    rows = list(rows)
    rows += [] if "cover" in origin else [landcover.CREDITS[0]]
    rows += [] if "satellite" in origin else [landcover.CREDITS[1]]
    rows += [] if "map" in origin else [osm.CREDIT]
    rows += [species.CREDIT] if plants else []
    rows += [source for landmark in famous for source in landmark.SOURCES]
    rows += [{"source": f"Poly Haven: {m.asset}", "license": "CC0", "credit": "Poly Haven", "url": f"https://polyhaven.com/a/{m.asset}"} for m in MATERIALS]
    rows += [{"source": p["title"], "license": p["license"], "credit": p["author"], "url": p["page"]} for p in (seen or {}).get("photos", []) if p["used"]]
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, ["source", "license", "credit", "url"])
        writer.writeheader()
        writer.writerows(rows)


CHART = np.array([[92, 88, 86], [96, 158, 62], [168, 172, 74], [186, 156, 128], [132, 142, 160], [232, 206, 134], [206, 84, 60], [124, 88, 60], [250, 250, 252], [44, 96, 52], [60, 60, 66], [196, 186, 170], [96, 88, 80]], np.float32)


def ground_picture(height: np.ndarray, grid: Grid, share: np.ndarray, local: np.ndarray) -> Image.Image:
    """Colour on the left, material on the right."""
    light = 0.35 + 0.8 * terrain.hillshade(height, grid.spacing)[::2, ::2, None]
    left = np.clip(encode(local[::2, ::2] * 2.0) * light, 0, 255)
    right = np.clip(CHART[share[:, ::2, ::2].argmax(0)] * light, 0, 255)
    return Image.fromarray(np.hstack([left, np.full((left.shape[0], 16, 3), 255.0), right]).astype(np.uint8))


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
