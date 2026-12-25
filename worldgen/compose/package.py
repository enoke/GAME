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
from ..indoors import store as indoors
from ..materials import AERIAL, LAID, MATERIALS, MATES
from ..sources import canopy, elevation, geology, landcover, osm, photos, species
from ..sources.geocode import Place
from . import bare_earth, bridges, buildings, drainage, falls, ground, guess, lakes, planting, plots, report, roads, skyline, street, terrain, town, walks, water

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
        "canopy": lambda: canopy.heights(frame, near_grid), "rock": lambda: geology.fetch(frame),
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
    osm.mark(frame, found.get("map", []))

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
    lake_mask = wet.copy()
    near, running = run_water(found["map"], near, near_grid, far, far_grid, wet, data.resolution, log)
    if running:
        wet |= running["wet"]
    near = terrain.lay_paths(near, near_grid, found["map"], wet)
    near = terrain.keep_edge(near, plots.level(near, near_grid, found["map"]), near_grid, BLEND_WIDTH / 4)
    for landmark in famous:
        if hasattr(landmark, "site"):
            before = near
            try:
                near = terrain.level_sites(near, near_grid, landmark.site(frame, lambda x, y: terrain.sample(before, near_grid, x, y), found["map"]))
            except LookupError as error:  # the edge of the map may cut off what it looks for
                log(f"      ground of {landmark.NAME} not shaped: {error}")
    replaced = lambda f: any(m.replaces(f) for m in famous)
    special, crowd = town.around(found["map"], frame, near_grid.half, replaced)
    houses = buildings.outlines(special, near_grid.half, replaced)
    built = build_landmarks(famous, frame, near, near_grid, found["map"], log)
    # Nobody should start inside a building or a landmark, under a bridge or in a closed yard.
    blocked = np.zeros(near.shape, bool)
    for model in built.values():
        blocked |= buildings.obstacles(model, near, near_grid)
    crowd = town.outside(crowd, blocked, near_grid)
    blocked |= buildings.mask(houses, near_grid) | town.outlines_mask(crowd, near_grid) | buildings.cover(bridges.spans(found["map"], near_grid.half), near_grid)
    walled, built_up = blocked | wet, blocked
    blocked = terrain.enclosed(walled, near, near_grid)
    wet_level = np.where(near <= SEA_FLOOR, 0.0, -np.inf) if sea else np.full(near.shape, -np.inf)
    for lake in waters:
        wet_level[lake["near"]] = lake["level"]
    if running:
        wet_level = np.where(running["wet"], running["level"], wet_level)
    soil = near
    decks = bridges.plan(found["map"], lambda x, y: np.maximum(terrain.sample(soil, near_grid, x, y), _over(wet_level, near_grid)(x, y)), near_grid.half, replaced)
    near = bridges.clear(soil, near_grid, decks)
    views = [m.VIEW for m in built if hasattr(m, "VIEW")]
    spawn = terrain.view_spawn(near, near_grid, *(frame.to_local(*p) for p in views[0]), blocked) if views else None
    spawn = spawn or lakes.shore_spawn(near, near_grid, far, far_grid, waters, found["map"], blocked) or terrain.find_spawn(near, near_grid, found["map"], blocked)
    seen = found.get("photos")
    reflect = ground.hide_buildings(ground.clear_haze(found["satellite"], found["cover"]), near_grid, found["map"] + crowd)
    # The colour of water is not that of its bed, and it reaches a few metres over the shore.
    reflect = np.where(ndimage.binary_dilation(found["cover"] == landcover.WATER, iterations=6)[..., None], np.nan, reflect)
    laid = walks.plan(found["map"], near, near_grid, wet, walks.settled(found["cover"], near_grid), lambda f: any(m.replaces(f) for m in famous),
                      green=ground.open_green(found["satellite"], found.get("canopy")), cobbles=not (rice := ground.rice_grows(place.lat, place.lon)), seen=found["satellite"], doors=walks.doorways(built.values()), rooms=walks.outlines(built.values()))
    share = ground.weights(near, near_grid, found["cover"], reflect, found["map"], data.resolution, rice=rice, laid=laid.done, leaves=found.get("canopy"), lakes=lake_mask, tree_line=planting.tree_line(place.lat, place.lon))
    ground.bed(share, lake_mask, "soil")
    if running is not None:
        falls.bare(share, near, near_grid, running["local"].falls)
        ground.bed(share, running["wet"])
    table = ground.palette(share, reflect, (seen or {}).get("colours", {}))
    distant = ground.backdrop(far, far_grid, found["far_cover"], found["far_satellite"], table)
    table = ground.under_trees(table)
    trees = planting.scatter(near, near_grid, share, found["cover"], found["satellite"], found["map"], walled, place.lat, chosen_trees(famous, frame, found["map"], log),
                            lon=place.lon, leaves=found.get("canopy"), houses=built_up, paths=walks.footways(laid), start=(spawn["x"], spawn["y"], spawn["heading"]), rooms=walks.outlines(built.values()))
    ground.under_crowns(share, trees, near_grid, found["map"], near)
    local = ground.colours(share, reflect, table)
    damp = ground.dampness(near, near_grid, wet, wet_level, running["local"].falls if running else ())

    log("[4/4] writing scene package")
    folder = scenes_dir / slug(place.name)
    folder.mkdir(parents=True, exist_ok=True)
    near.astype("<f4").tofile(folder / "near.r32")
    Image.fromarray((walled * 1 + built_up * 1).astype(np.uint8)).save(folder / "walled.png")  # 1 water, 2 walls; for replant()
    shown = lakes.export(folder, waters, near, near_grid, far, far_grid)
    raised = float(np.median((near - terrain.sample(data.far, far_grid, *np.meshgrid(near_grid.x(), near_grid.y())))[400:-400:30, 400:-400:30]))
    far = terrain.tuck_under(far, far_grid, near, near_grid)
    far.astype("<f4").tofile(folder / "far.r32")
    ground.control_map(share).astype("<u4").tofile(folder / "control.u32")
    Image.fromarray(ground.tint(local, share, table, near_grid, damp), "RGBA").save(folder / "tint.png", compress_level=3)
    Image.fromarray(distant).save(folder / "far_colour.png", compress_level=3)
    flowing = write_water(folder, running, near, near_grid, log) if running else None
    if flowing:
        flowing["colour"] = water.tone((seen or {}).get("colours", {}))
    models = write_models(folder, frame, near, near_grid, found["map"], houses, built, wet_level, log, decks)
    (folder / "features.json").write_text(json.dumps(found["map"], ensure_ascii=False), "utf-8")
    streets = write_streets(folder, laid, found["map"], near, near_grid, wet, found["cover"], walled, log, walks.outlines(built.values()), crowd, (place.lat, place.lon))
    settled = town.write(folder / "town.land", crowd, near, near_grid, found["map"])
    log(f"      {settled:,} houses of the survey")
    houses_afar = skyline.write(folder, frame, near_grid.half, far, far_grid, log)
    woods = planting.write(folder / "trees.bin", planting.tiles(trees, near_grid.half))
    log(f"      {len(trees['x']):,} trees")

    plants = found.get("plants")
    used = (seen or {}).get("used", 0)
    evidence = {
        "地形": f"{data.source}（精度約 {data.resolution:g} 公尺）", "地表分類": origin.get("cover", "ESA WorldCover 10 公尺"),
        "顏色": origin.get("satellite", "Sentinel-2 衛星影像") + (f"，{used} 張照片" if used else "，沒有照片"),
        "樹木": "Meta 與 WRI 樹冠高度圖（1 公尺）" if "canopy" in found else "由地表分類推算",
        "河流、步道與建物": origin.get("map", f"OpenStreetMap，{len(found['map'])} 項"),
        "植物": f"GBIF，{plants['records']:,} 筆紀錄" if plants else "無",
    }
    materials = ground.listing(table, place.lat, place.lon)
    scene = {
        "version": FORMAT_VERSION,
        "name": place.name, "label": place.label, "kind": place.kind, "lat": place.lat, "lon": place.lon,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elevation": {"source": data.source, "resolution": data.resolution, "datum_shift": data.datum_shift, "filled": data.filled, "above_backdrop": raised},
        "near": {"file": "near.r32", "size": NEAR_SIZE, "spacing": NEAR_SPACING, "min": float(near.min()), "max": float(near.max())},
        "far": {"file": "far.r32", "size": FAR_SIZE, "spacing": FAR_SPACING, "min": float(far.min()), "max": float(far.max())},
        "sea": sea,
        "spawn": spawn,
        "ground": {"control": "control.u32", "tint": "tint.png", "far_colour": "far_colour.png", "materials": materials},
        "models": models, "lakes": shown, "woods": {"file": "trees.bin", "tiles": woods}, "features": "features.json", "plants": (plants or {}).get("plants", []),
        "photos": {"used": used, "colours": (seen or {}).get("colours", {}), "seen": (seen or {}).get("seen", {})},
        "evidence": evidence, "missing": failed,
    }
    if beds := (found.get("rock") or {}).get("beds"):
        scene["leaves_of_rock"] = beds
    if flowing:
        scene["water"] = flowing
    if streets:
        scene["streets"] = streets
    if houses_afar:
        scene["skyline"] = houses_afar
    if settled:
        scene["town"] = {"file": "town.land", "count": settled}
    write_credits(folder / "credits.csv", [*data.credits, *([skyline.CREDIT] if houses_afar else []), *([geology.CREDIT] if "rock" in found else [])], origin, plants, seen, famous)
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


def write_streets(folder: Path, laid: walks.Plan, features: list[dict], near: np.ndarray, grid: Grid, wet: np.ndarray, cover: np.ndarray, walled: np.ndarray, log, rooms=(), others=(), place=(0.0, None)) -> dict | None:
    """Roads, footpaths, parking places, what stands along them, and a map of their edges."""
    from ..region import files

    limit, urban = grid.half - 60, walks.urban(cover, grid)
    lines = roads.lines(features, limit)
    strips = roads.build(lines, near, grid, limit, wet, urban, [p.shape for p in laid.pieces if walks.CARS <= p.style < walks.RUNNING])
    if strips:
        strips["vertex"] = walks.lift(strips["vertex"], strips["index"], near, grid)
    lanes = walks.tiles({k: v for k, v in strips.items() if k != "index"}, strips["index"]) if strips else {}
    sheets, ramps = walks.build(laid, near, grid, wet)
    rails = street.rails(features, near, grid, limit, planting.tree_line(*place))
    if not lanes and not sheets and not rails:
        return None
    sections = {f"{kind}.{tile}.{k}": v for kind, found in (("road", lanes), ("walk", sheets)) for tile, parts in found.items() for k, v in parts.items()}
    if ramps is not None:
        sections["ramps"] = ramps
    kerb = town.streets(features, grid)[0]
    things = [street.place(lines, near, grid, limit, walled, kerb, urban, 7, features), street.lanterns(features, lines, near, grid, limit, walled, kerb), street.park(laid.cars, laid.scooters, near, grid, 7, laid.bikes), street.rentals(features, lines, near, grid, limit, walled, kerb, 7), street.stops(features, lines, near, grid, limit, 7), rails]
    paths = walks.footways(laid)
    things = [street.off_paths(t, paths, near, kerb, grid) for t in things]
    sections["paths"] = np.concatenate([np.column_stack([np.asarray(p.exterior.coords)[:, :2], np.full(len(p.exterior.coords), i)]) for i, p in enumerate(paths)] or [np.zeros((0, 3))]).astype("<f4")  # for replant()
    sections |= {f"street.{kind}": np.concatenate([t[kind] for t in things if kind in t]).astype("<f4") for kind in {k for t in things for k in t}}
    files.write(folder / "streets.land", sections, {"kind": "streets", "roads": list(lanes), "walks": list(sheets)})
    walks.borders(laid, [*features, *others], grid.half, rooms).save(folder / "borders.png", compress_level=3)
    log(f"      {len(lines)} roads, {len(laid.pieces)} paths and squares, {sum(len(v) for v in laid.cars)} places to park")
    return {"file": "streets.land", "borders": "borders.png"}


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
    """Build the models of a finished package again, without downloading or shaping the ground. For work on a landmark.

    only: module names of the landmarks to build, separated by commas, "buildings" for the mapped houses, "town" for those of the survey and "skyline" for those in the distance."""
    wanted = [w for w in only.split(",") if w]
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
            try:
                landmark.site(frame, lambda x, y: terrain.sample(near, grid, x, y), features)  # replaces() may rely on it
            except LookupError:
                pass  # it lies half outside the map
    osm.mark(frame, features)
    chosen = [m for m in famous if not wanted or m.__name__.rsplit(".", 1)[-1] in wanted]
    houses, settled = [], 0
    replaced = lambda f: any(m.replaces(f) for m in famous)
    if not wanted or "buildings" in wanted:
        mapped = town.around(features, frame, grid.half, replaced)[0] if "town" in scene else features  # town.land with the others stays as it is
        houses = buildings.outlines(mapped, grid.half, replaced)
    built = build_landmarks(famous if "town" in wanted else chosen, frame, near, grid, features, log)
    if "town" in wanted:
        solid = np.zeros(near.shape, bool)
        for model in built.values():
            solid |= buildings.obstacles(model, near, grid)
        settled = town.write(folder / "town.land", town.outside(town.around(features, frame, grid.half, replaced)[1], solid, grid), near, grid, features)
    fresh = write_models(folder, frame, near, grid, features, houses, {m: model for m, model in built.items() if m in chosen}, None, log)
    far_grid = Grid(scene["far"]["size"], scene["far"]["spacing"])
    houses_afar = None if wanted and "skyline" not in wanted else skyline.write(folder, frame, grid.half, np.fromfile(folder / "far.r32", "<f4").reshape(far_grid.size, far_grid.size), far_grid, log)
    # Another run may have changed the list in the meantime, so read it again.
    scene = json.loads((folder / "scene.json").read_text("utf-8"))
    names = {m["name"] for m in fresh}
    scene["models"] = [m for m in scene["models"] if m["name"] not in names] + fresh
    if settled:
        scene["town"] = {"file": "town.land", "count": settled}
    if houses_afar:
        scene["skyline"] = houses_afar
        with open(folder / "credits.csv", newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        if skyline.CREDIT["source"] not in {row["source"] for row in rows}:
            write_rows(folder / "credits.csv", [*rows, skyline.CREDIT])
    (folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2), "utf-8")


def replant(name: str, scenes_dir: Path = SCENES_DIR, log=print) -> None:
    """Plant the trees of a finished package again. The ground, the houses and the water stay as they are."""
    from ..region import files

    folder = scenes_dir / name
    scene = json.loads((folder / "scene.json").read_text("utf-8"))
    features = json.loads((folder / "features.json").read_text("utf-8"))
    frame, grid = LocalFrame(scene["lat"], scene["lon"]), Grid(scene["near"]["size"], scene["near"]["spacing"])
    near = np.fromfile(folder / "near.r32", "<f4").reshape(grid.size, grid.size)
    famous = landmarks.inside(frame, grid.half)
    for landmark in famous:
        if hasattr(landmark, "amend"):
            landmark.amend(features)
    cover, leaves = landcover.classes(frame, grid), canopy.heights(frame, grid)
    share = ground.shares(np.fromfile(folder / "control.u32", "<u4").reshape(grid.size, grid.size))
    if (folder / "walled.png").exists():
        solid = np.asarray(Image.open(folder / "walled.png"))
    else:  # made before that was kept
        solid = buildings.mask(buildings.outlines(features, grid.half), grid) * 2
    rooms = []  # they may have become others since
    for listing in folder.glob("indoors/*/index.json"):
        for house in json.loads(listing.read_text("utf-8")):
            c, s = np.cos(house["turn"]), np.sin(house["turn"])
            rooms.append(np.asarray(house["outline"], float) @ np.array([[c, s], [-s, c]]) + house["at"])
    for lake in scene.get("lakes", []):
        ring = np.array(lake["outline"], float).reshape(-1, 2)
        if len(ring) > 2:
            solid = np.maximum(solid, buildings.cover(shapely.get_parts(shapely.Polygon(ring).buffer(0)), grid, 1.0) & (near < lake["level"] + 0.15))
    paths = []
    if (folder / "streets.land").exists() and (rows := files.read(folder / "streets.land")[1].get("paths")):
        rows = np.frombuffer(rows, "<f4").reshape(-1, 3).astype(float)
        paths = [shapely.Polygon(ring).buffer(0) for ring in np.split(rows[:, :2], np.nonzero(np.diff(rows[:, 2]))[0] + 1)]
    trees = planting.scatter(near, grid, share, cover, landcover.reflectance(frame, grid), features, solid > 0, scene["lat"], chosen_trees(famous, frame, features, log),
                            lon=scene["lon"], leaves=leaves, houses=solid > 1, paths=paths, start=tuple(scene["spawn"][k] for k in ("x", "y", "heading")), rooms=rooms)
    woods = planting.write(folder / "trees.bin", planting.tiles(trees, grid.half))
    scene = json.loads((folder / "scene.json").read_text("utf-8"))  # another run may have changed it in the meantime
    scene["woods"]["tiles"] = woods
    (folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2), "utf-8")
    with open(folder / "credits.csv", newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if canopy.CREDIT["source"] not in {row["source"] for row in rows}:  # built before the map of leaves was used
        write_rows(folder / "credits.csv", [*rows, canopy.CREDIT])
    log(f"      {len(trees['x']):,} trees")


def chosen_trees(famous: list, frame: LocalFrame, features: list[dict], log) -> list[dict]:
    """Trees that landmarks ask for by name."""
    result = []
    for landmark in famous:
        if hasattr(landmark, "trees"):
            try:
                result += [{"species": t["species"], "x": round(float(t["x"]), 2), "y": round(float(t["y"]), 2), "height": round(float(t["height"]), 1)} | ({"turn": float(t["turn"])} if "turn" in t else {}) | ({"court": True} if t.get("court") else {}) for t in landmark.trees(frame, features)]
            except Exception as error:
                log(f"      trees of {landmark.NAME} failed: {type(error).__name__}: {error}")
    return result


def _over(level: np.ndarray, grid: Grid):
    """The height of the water at places in metres."""
    return lambda x, y: level[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))]


def write_models(folder: Path, frame: LocalFrame, near: np.ndarray, grid: Grid, features: list[dict], houses: list, built: dict, wet_level: np.ndarray | None, log, decks: list | None = None) -> list[dict]:
    """Save ordinary buildings, bridges and landmarks as models. Without wet_level the bridges are left as they are."""
    ground_at = lambda x, y: terrain.sample(near, grid, x, y)
    target = folder / "models"
    target.mkdir(exist_ok=True)
    models = []
    if houses:
        city = buildings.build(houses, near, grid, (frame.lat, frame.lon))
        if city.triangles:
            city.write(target / "buildings.glb", ground=ground_at, fine=0.8)
            models.append({"name": "建物", "file": "models/buildings.glb", "count": len(houses), "triangles": city.triangles})
            log(f"      {len(houses)} buildings, {city.triangles:,} triangles")
    spans, count = bridges.build(features if wet_level is not None else [], near, grid, _over(wet_level, grid), lambda f: any(m.replaces(f) for m in built), decks)
    if spans.triangles:
        spans.write(target / "bridges.glb", ground=ground_at)
        models.append({"name": "橋", "file": "models/bridges.glb", "count": count, "triangles": spans.triangles})
        log(f"      {count} bridges, {spans.triangles:,} triangles")
    for landmark, model in built.items():
        key = landmark.__name__.rsplit(".", 1)[-1]
        if not model.triangles:  # it only corrects the map
            continue
        try:
            middle = np.mean(model.bounds(), 0)
            model.write(target / f"{key}.glb", ground=ground_at, middle=middle)
            entry = {"name": landmark.NAME, "file": f"models/{key}.glb", "triangles": model.triangles, "floodlight": getattr(landmark, "FLOODLIGHT", 0.0)}
            if hasattr(landmark, "build_far"):
                landmark.build_far(frame, ground_at, features).write(target / f"{key}_far.glb", ground=ground_at, coarse=True, middle=middle)
                entry |= {"far": f"models/{key}_far.glb", "switch": getattr(landmark, "SWITCH", 900.0)}
            if getattr(model, "houses", None):
                indoors.write(folder / "indoors" / key, model, log)
                entry["indoors"] = f"indoors/{key}"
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
    rows += [canopy.CREDIT]
    rows += [species.CREDIT] if plants else []
    rows += [source for landmark in famous for source in landmark.SOURCES]
    rows += [{"source": f"Poly Haven: {asset}", "license": "CC0", "credit": "Poly Haven", "url": f"https://polyhaven.com/a/{asset}"} for asset in sorted({m.asset for m in (*MATERIALS, *MATES, *AERIAL, *LAID)} - {""})]
    rows += [{"source": p["title"], "license": p["license"], "credit": p["author"], "url": p["page"]} for p in (seen or {}).get("photos", []) if p["used"]]
    write_rows(path, rows)


def write_rows(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, ["source", "license", "credit", "url"])
        writer.writeheader()
        writer.writerows(rows)


CHART = np.array([[92, 88, 86], [96, 158, 62], [168, 172, 74], [186, 156, 128], [132, 142, 160], [232, 206, 134], [206, 84, 60], [124, 88, 60], [250, 250, 252], [44, 96, 52], [60, 60, 66], [196, 186, 170], [96, 88, 80], [120, 190, 80], [104, 150, 96]], np.float32)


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
