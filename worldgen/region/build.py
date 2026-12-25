"""Build a region: the data once, then its squares side by side in several processes, then the view into the distance."""

from __future__ import annotations

import json
import pickle
import time
import zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

from .. import landmarks
from ..compose import buildings, ground, package, terrain, town, walks, water
from ..geo import Grid
from ..indoors import store as indoors
from ..sources import canopy, elevation_taiwan, geology, houses_taiwan, landcover, osm
from . import CELLS, CORE, SIDE, SPACING, WIDE_HALF, WIDE_SIZE, WIDE_SPACING, FAR_SIZE, FAR_SPACING, Region, plan as planning, sources
from .square import REACH, Builder

WORKERS = 4
VIEW = 8.0  # metres per pixel of the picture of the land beyond the loaded squares

_builder: Builder | None = None
_colours: dict | None = None


def _start(name: str) -> None:
    global _builder
    _builder = Builder(Region.load(name))


def _sample(square: tuple) -> tuple:
    return _builder.sample(*square)


def _prepare(name: str) -> list[str]:
    messages = []
    _builder.prepare(next(m for m in landmarks.everything() if m.__name__.rsplit(".", 1)[-1] == name), messages.append)
    return messages


def _ground(square: tuple) -> tuple:
    """The finished ground of a square, for landmarks to stand on."""
    land = _builder.shape(*square, log=lambda text: None)
    path = _builder.region.work / "ground" / f"{square[0]}_{square[1]}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, land["near"][CORE])
    return square


class Mosaic:
    """The finished ground around a landmark, put together from squares."""

    def __init__(self, builder: Builder):
        self.builder, self.open = builder, {}

    def _square(self, column: int, row: int):
        if (column, row) not in self.open:
            path = self.builder.region.work / "ground" / f"{column}_{row}.npy"
            self.open[column, row] = np.load(path, mmap_mode="r") if path.exists() else None
        return self.open[column, row]

    def __call__(self, x, y):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        fx, fy = np.ravel(x) / SPACING, -np.ravel(y) / SPACING
        result = self.builder.raw(np.ravel(x), np.ravel(y))
        c, r = np.floor(fx).astype(int), np.floor(fy).astype(int)
        total, known = np.zeros(len(fx)), np.ones(len(fx), bool)
        for dc, dr in ((0, 0), (1, 0), (0, 1), (1, 1)):
            cc, rr = c + dc, r + dr
            column, row = cc // CELLS, rr // CELLS
            weight = np.abs(1 - dc - (fx - c)) * np.abs(1 - dr - (fy - r))
            for key in set(zip(column.tolist(), row.tolist())):
                here = (column == key[0]) & (row == key[1])
                field = self._square(*key)
                if field is None:
                    known &= ~here
                else:
                    total[here] += weight[here] * field[rr[here] - key[1] * CELLS, cc[here] - key[0] * CELLS]
        return np.where(known, total, result).reshape(x.shape)


def _stamp(module) -> int:
    """Changes whenever the source of a landmark does."""
    path = Path(module.__file__)
    files = sorted(path.parent.glob("*.py")) if path.name == "__init__.py" else [path]
    files += [p for part in getattr(module, "NEEDS", ()) for p in sorted((Path(landmarks.__file__).parent.parent / part).glob("*.py"))]
    shared = sorted(Path(landmarks.__file__).parent.glob("_[a-z]*.py"))
    for file in files:  # grows on the way: what several landmarks share, and what that needs in turn
        text = file.read_text("utf-8")
        files += [p for p in shared if p not in files and p.stem in text]
    return zlib.crc32(b"".join(p.read_bytes() for p in files))


def _landmark(name: str) -> dict | None:
    """Model of one landmark with its place, and where it is solid."""
    module = next(m for m in landmarks.everything() if m.__name__.rsplit(".", 1)[-1] == name)
    region = _builder.region
    x, y = (round(v / SPACING) * SPACING for v in region.frame.to_local(*module.POSITION))
    frame = region.frame.moved(x, y)
    reach = getattr(module, "REACH", REACH)
    famous = [m for m in landmarks.everything() if max(abs(v) for v in frame.to_local(*m.POSITION)) < reach + getattr(m, "REACH", REACH)]
    messages = []
    features = _builder.features(frame, reach + 500, famous, messages.append)
    mosaic = Mosaic(_builder)
    at = lambda px, py: mosaic(np.asarray(px) + x, np.asarray(py) + y)
    landmarks.settle(famous, frame, at, features)
    folder = region.folder / "landmarks"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        model = module.build(frame, at, features)
        middle = np.mean(model.bounds(), 0)
        model.write(folder / f"{name}.glb", ground=at, middle=middle)
        entry = {"name": module.NAME, "key": name, "stamp": _stamp(module), "file": f"landmarks/{name}.glb", "x": x, "y": y, "triangles": model.triangles, "floodlight": getattr(module, "FLOODLIGHT", 0.0)}
        low, high = model.bounds()
        entry["reach"] = round(float(np.abs(np.concatenate([low[:2], high[:2]])).max()), 1)
        if hasattr(module, "build_far"):
            module.build_far(frame, at, features).write(folder / f"{name}_far.glb", ground=at, coarse=True, middle=middle)
            entry |= {"far": f"landmarks/{name}_far.glb", "switch": getattr(module, "SWITCH", 900.0)}
        if getattr(model, "houses", None):
            indoors.write(region.folder / "indoors" / name, model, messages.append, workers=3)
            entry["indoors"] = f"indoors/{name}"
        size = int(np.ceil((entry["reach"] + 8) / SPACING)) * 2
        grid = Grid(size, SPACING)
        gx, gy = np.meshgrid(grid.x(), grid.y())
        mask = buildings.obstacles(model, at(gx, gy).astype(np.float32), grid, 2.0)
        rooms = [np.column_stack([np.full(len(r), k), np.asarray(r)[:, :2] + (x, y)]) for k, r in enumerate(getattr(model, "footprints", ()))]
        np.savez_compressed(region.work / "ground" / f"{name}_solid.npz", mask=mask, column=round(x / SPACING) - size // 2, row=round(-y / SPACING) - size // 2, rooms=np.concatenate(rooms) if rooms else np.zeros((0, 3)), doors=walks.doorways([model]) + (x, y, 0, 0, 0, 0))
        known = [frame.to_local(*p) for p in module.VIEW] if hasattr(module, "VIEW") else None
        found = viewpoint(mask, grid, features, (low, high), known, _houses(frame, grid, features, mask))
        if found:
            entry["view"] = [round(float(v), 1) for v in np.asarray(found) + (x, y, x, y)]
        entry["sources"] = module.SOURCES
        return entry
    except Exception as error:
        return {"name": module.NAME, "key": name, "error": f"{type(error).__name__}: {error}"}


def _houses(frame, grid: Grid, features: list[dict], solid: np.ndarray) -> np.ndarray:
    """Where ordinary houses stand around a landmark. Those in its place make way for it."""
    houses = [f for f in features if f["kind"] == "building" and f["shape"] == "area" and len(f["points"]) > 2]
    if houses_taiwan.covers(frame.lat, frame.lon):
        houses += houses_taiwan.features(frame, grid.half)
    near = ndimage.binary_dilation(solid, iterations=2)
    inside = lambda f: near[tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(*np.asarray(f["points"], float)[:, :2].T))].mean() > 0.4
    return town.outlines_mask([f for f in houses if not inside(f)], grid, 0)


def viewpoint(mask: np.ndarray, grid: Grid, features: list[dict], bounds, known=None, houses: np.ndarray | None = None) -> tuple | None:
    """Where to stand for a sight and what to look at, (x, y, x, y): the free place closest to the known one, or one on a road at a good distance."""
    free = ~ndimage.binary_dilation(mask, iterations=1)
    if houses is not None:
        free &= ~ndimage.binary_dilation(houses, iterations=1)
    if known:
        spot, sight = known
        if np.abs(spot).max() < grid.half:
            row, col = np.nonzero(free)
            x, y = grid.x()[col], grid.y()[row]
            i = int(np.hypot(x - spot[0], y - spot[1]).argmin())
            cell = grid.index(*spot)
            if not free[int(round(float(cell[0]))), int(round(float(cell[1])))]:
                spot = x[i], y[i]
        return *spot, *sight
    if not mask.any():
        return None
    low, high = bounds
    row, col = np.nonzero(mask)
    solid = np.column_stack([grid.x()[col], grid.y()[row]])
    middle = np.median(solid, 0)
    tree = cKDTree(solid)
    wanted = np.clip(1.1 * (high[2] - low[2]) + 6, 12, 90)
    best = None
    for item in features:
        if item["kind"] == "highway" and item["shape"] == "line" and item["tags"].get("tunnel", "no") == "no" and item["tags"].get("bridge", "no") == "no" and not item["type"].startswith(("motorway", "trunk")):
            line = np.asarray(item["points"], float)[:, :2]
            for a, b in zip(line, line[1:]):
                spots = a + (b - a) * np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 6)))[:, None]
                away, closest = tree.query(spots)
                score = np.abs(away - wanted) + 0.15 * np.hypot(*(spots - middle).T)
                score[away < 5] += 500
                if houses is not None:  # nothing may stand in the way
                    way = spots[:, None] + (solid[closest] - spots)[:, None] * np.linspace(0, 0.95, 24)[None, :, None]
                    cells = tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(way[..., 0], way[..., 1]))
                    score += 60 * houses[cells].any(1)
                    score[~free[cells[0][:, 0], cells[1][:, 0]]] += 500
                i = int(score.argmin())
                if best is None or score[i] < best[0]:
                    best = float(score[i]), spots[i]
    return (*best[1], *middle) if best and best[0] < 300 else None


def _dress(square: tuple) -> dict:
    global _colours
    region = _builder.region
    if _colours is None:
        _colours = _known_colours(region)
    messages = []
    land = _builder.shape(*square, log=messages.append)
    standing, rooms, doors = [], [], [np.zeros((0, 6))]
    for module in land["famous"]:
        path = region.work / "ground" / f"{module.__name__.rsplit('.', 1)[-1]}_solid.npz"
        if path.exists():
            with np.load(path) as data:
                standing.append((data["mask"], int(data["column"]), int(data["row"])))
                if "rooms" in data:
                    rooms += [data["rooms"][data["rooms"][:, 0] == k, 1:] for k in range(int(data["rooms"][:, 0].max(initial=-1)) + 1)]
                if "doors" in data:
                    doors.append(data["doors"])
    entry = _builder.dress(*square, land, _colours, standing, messages.append, rooms, np.concatenate(doors))
    path = region.work / "squares" / f"{square[0]}_{square[1]}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry | {"messages": messages}, ensure_ascii=False), "utf-8")
    return entry | {"messages": messages}


def _known_colours(region: Region) -> dict:
    with open(region.work / "colours.pkl", "rb") as handle:
        colours = pickle.load(handle)
    return colours | {"table": ground.complete(colours["table"])}


def _spread(squares: list, count: int) -> list:
    """Some squares from all over the region."""
    if len(squares) <= count:
        return squares
    points = np.array(squares, float)
    chosen = [int(np.abs(points - points.mean(0)).sum(1).argmin())]
    while len(chosen) < count:
        chosen.append(int(np.min([np.hypot(*(points - points[i]).T) for i in chosen], 0).argmax()))
    return [squares[i] for i in chosen]


def build(name: str, areas: list[str], only: list[str] | None = None, squares: list[tuple[int, int]] | None = None, force: bool = False, log=print) -> Path:
    """Build the squares of the areas in only (or all areas). Finished squares are kept unless force is set or they are named."""
    started = time.time()
    say = lambda text: log(f"{time.time() - started:6.0f} s {text}")
    try:
        region = Region.load(name)
    except FileNotFoundError:
        region = Region.create(name, areas)
    wanted = squares or list(dict.fromkeys(s for area in only or region.areas for s in region.squares(area)))
    done = lambda s: (region.work / "squares" / f"{s[0]}_{s[1]}.json").exists()
    stale = _changed(region)
    todo = [s for s in wanted if force or squares or s in stale or not done(s)]
    say(f"[1/5] data for {len(todo)} squares of {SIDE / 1000:.3f} km")
    sources.download(region, log)
    sources.houses(region, todo, log)
    if not (region.work / "plan.pkl").exists():
        planning.make(region, say)

    say("[2/5] colours of the region")
    with ProcessPoolExecutor(WORKERS, initializer=_start, initargs=(name,)) as pool:
        if not (region.work / "colours.pkl").exists():
            from ..analysis import photo_colours
            from ..sources import photos

            everywhere = list(dict.fromkeys(s for area in region.areas for s in region.squares(area)))
            waiting = [pool.submit(_sample, s) for s in _spread(everywhere, 12)]
            seen = {}
            try:  # photographs of the first area say what colours the season has
                middle = next(iter(region.areas.values())).representative_point()
                from ..geo import LocalFrame

                seen = photo_colours.analyse(photos.search(LocalFrame(middle.y, middle.x), (next(iter(region.areas)),), log=log), middle.y, log)
            except Exception as error:
                log(f"      no photographs: {error}")
            colours = planning.colours(region, [w.result() for w in waiting], seen.get("colours", {}))
            colours["photos"] = seen
            try:
                colours["beds"] = geology.fetch(region.frame)["beds"]
            except Exception as error:
                log(f"      no geological map: {error}")
            with open(region.work / "colours.pkl", "wb") as handle:
                pickle.dump(colours, handle)

        say("[3/5] landmarks")
        entries = _landmarks(region, pool, todo, force, say)
        say(f"[4/5] {len(todo)} squares")
        waiting, finished, broken = {pool.submit(_dress, s): s for s in todo}, 0, []
        for job in as_completed(waiting):
            finished += 1
            try:
                entry = job.result()
            except Exception as error:  # the others are still worth having; this one is tried again next time
                broken.append(waiting[job])
                say(f"      square {waiting[job]} failed: {type(error).__name__}: {error}")
                continue
            for message in entry["messages"]:
                log(message)
            if finished % 10 == 0 or finished == len(todo):
                say(f"      {finished} of {len(todo)} squares")
    say("[5/5] the view into the distance")
    distance(region, log)
    describe(region, entries)
    say(f"ready: {region.folder}" + (f", but {len(broken)} squares failed: {broken}" if broken else ""))
    return region.folder


def _reached(region: Region, module) -> set:
    """The squares that a landmark touches."""
    x, y = region.frame.to_local(*module.POSITION)
    reach = getattr(module, "REACH", REACH)
    return {(c, r) for c in range(int(np.floor((x - reach) / SIDE)), int(np.floor((x + reach) / SIDE)) + 1) for r in range(int(np.floor((-y - reach) / SIDE)), int(np.floor((-y + reach) / SIDE)) + 1)}


def _changed(region: Region) -> set:
    """Squares with a landmark that is new or was worked on since they were built."""
    path = region.work / "landmarks.json"
    ready = {e["key"]: e.get("stamp") for e in json.loads(path.read_text("utf-8"))} if path.exists() else {}
    return {s for m in landmarks.everything() if ready.get(m.__name__.rsplit(".", 1)[-1]) != _stamp(m) for s in _reached(region, m)}


def _landmarks(region: Region, pool, todo: list, force: bool, say) -> list[dict]:
    """Build the landmarks in the wanted squares. The list of all that are ready is kept in landmarks.json."""
    path = region.work / "landmarks.json"
    ready = {e["key"]: e for e in json.loads(path.read_text("utf-8"))} if path.exists() else {}
    wanted, needed, close = [], set(), []
    for module in landmarks.everything():
        x, y = region.frame.to_local(*module.POSITION)
        home = int(np.floor(x / SIDE)), int(np.floor(-y / SIDE))
        key = module.__name__.rsplit(".", 1)[-1]
        reach = getattr(module, "REACH", REACH) + 50
        far = min((max(abs((c + 0.5) * SIDE - x), abs(-(r + 0.5) * SIDE - y)) for c, r in todo), default=np.inf)
        fresh = home in set(todo) and (force or key not in ready or ready[key].get("stamp") != _stamp(module))
        if far < reach + SIDE / 2 + 400 and (fresh or not (region.work / "ground" / f"{key}_place.pkl").exists()):
            close.append(key)
        if fresh:
            wanted.append(key)
            needed |= {(c, r) for c in range(int(np.floor((x - reach) / SIDE)), int(np.floor((x + reach) / SIDE)) + 1) for r in range(int(np.floor((-y - reach) / SIDE)), int(np.floor((-y + reach) / SIDE)) + 1)}
    for messages in pool.map(_prepare, close):
        for message in messages:
            say(message)
    if wanted:
        inside = set(s for area in region.areas for s in region.squares(area))
        list(pool.map(_ground, sorted(needed & inside)))
        say(f"      ground under {len(wanted)} landmarks")
        for entry in pool.map(_landmark, wanted):
            if "error" in entry:
                say(f"      {entry['name']} failed: {entry['error']}")
                ready.pop(entry["key"], None)
            else:
                ready[entry["key"]] = entry
                say(f"      {entry['name']}, {entry['triangles']:,} triangles")
        path.write_text(json.dumps(list(ready.values()), ensure_ascii=False, indent=1), "utf-8")
        for file in (region.work / "ground").glob("*.npy"):  # 4 MB each, and made anew whenever a landmark needs them
            file.unlink()
    return list(ready.values())


# ---------------------------------------------------------------- the distance

def distance(region: Region, log=print) -> None:
    """Heights and colours of the land beyond the loaded squares, in two rings: 16 m to the edge of the region, then 60 m."""
    folder, base = region.folder, region.work / "wide.npz"
    folder.mkdir(parents=True, exist_ok=True)
    if not base.exists():
        sources.use(region)
        colours = _known_colours(region)
        plan = planning.load(region)
        grid = sources.wide_grid()
        from .. import cache

        cache.keep_arrays = True
        far_height, far_colour = planning.far(region, colours["table"])
        cache.keep_arrays = False
        reflect = landcover.reflectance(region.frame, grid)
        colour = ground.backdrop(plan["raw"], grid, plan["cover"], reflect, colours["table"])
        np.savez_compressed(base, height=plan["raw"], colour=colour, wet=(plan["cover"] == landcover.WATER), far_height=far_height, far_colour=far_colour)
    with np.load(base) as data:
        height, colour, wet = data["height"].copy(), data["colour"], data["wet"]
        far_height, far_colour = data["far_height"].copy(), data["far_colour"]
    side = int(WIDE_SPACING / VIEW)
    picture = np.asarray(Image.fromarray(colour).resize((WIDE_SIZE * side, WIDE_SIZE * side), Image.BICUBIC)).copy()
    damp = np.where(wet, 255, 0).astype(np.uint8)
    middle, each = WIDE_SIZE // 2, int(SIDE / WIDE_SPACING)
    for path in (region.work / "patches").glob("*.npz"):
        column, row = (int(v) for v in path.stem.split("_"))
        with np.load(path) as data:
            r, c = middle + row * each, middle + column * each
            height[r:r + each, c:c + each] = data["height"]
            picture[r * side:(r + each) * side, c * side:(c + each) * side] = data["colour"]
            damp[r:r + each, c:c + each] = data["wet"].reshape(each, 2, each, 2).mean((1, 3))
    # Towards its edge the finer ring takes the heights of the coarse one, which shows tree tops and roofs.
    grid, outer = sources.wide_grid(), Grid(FAR_SIZE, FAR_SPACING)
    line = grid.x()
    out = np.maximum(np.abs(line)[None], np.abs(line)[:, None])
    t = np.clip((WIDE_HALF - 200 - out) / 2500, 0, 1)
    rim = t < 1
    rows, cols = np.nonzero(rim)
    height[rim] = height[rim] * t[rim] + terrain.sample(far_height, outer, line[cols], -line[rows]) * (1 - t[rim])
    inside = np.maximum(np.abs(outer.x())[None], np.abs(outer.y())[:, None]) < WIDE_HALF - 400
    far_height[inside] -= 60  # hidden below the finer ring
    store = lambda name, data: (folder / name).write_bytes(zlib.compress(np.ascontiguousarray(data).tobytes(), 6))
    jobs = [lambda: store("wide_height.z", (np.round(height * 16) / 16).astype("<f4")), lambda: store("wide_wet.z", damp), lambda: (folder / "wide_colour.z").write_bytes(zlib.compress(_blocks(picture), 6)),
            lambda: store("far_height.z", (np.round(far_height * 8) / 8).astype("<f4")), lambda: (folder / "far_colour.z").write_bytes(zlib.compress(_blocks(np.asarray(Image.fromarray(far_colour).resize((2048, 2048), Image.BICUBIC))), 6))]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda job: job(), jobs))


def _blocks(picture: np.ndarray) -> bytes:
    """The picture and all its smaller copies in the packed format of the graphics card (BC1)."""
    import io

    image, parts = Image.fromarray(picture), []
    sizes = [image.size[0] >> k for k in range(int(np.log2(image.size[0])) + 1)]

    def pack(size: int) -> bytes:
        small = image.resize((size, size), Image.BOX) if size != image.size[0] else image
        if size < 4:  # a block is 4 pixels wide
            small = small.resize((4, 4), Image.NEAREST)
        # Strips in parallel: packing is slow and runs without holding up Python.
        width = small.size[0]
        step = max(4, width // 8 // 4 * 4) if width >= 64 else width

        def strip(top: int) -> bytes:
            out = io.BytesIO()
            small.crop((0, top, width, min(top + step, width))).convert("RGB").save(out, "DDS", pixel_format="DXT1")
            return out.getvalue()[128:]

        with ThreadPoolExecutor(6) as pool:
            return b"".join(pool.map(strip, range(0, width, step)))

    for size in sizes:
        parts.append(pack(size))
    return b"".join(parts)


def describe(region: Region, famous: list[dict]) -> None:
    """scene.json, which the game reads first, and the list of sources."""
    colours = _known_colours(region)
    entries = [json.loads(p.read_text("utf-8")) for p in sorted((region.work / "squares").glob("*.json"))]
    squares = [{k: v for k, v in e.items() if k != "messages"} for e in entries]
    table = ground.under_trees(colours["table"])
    materials = ground.listing(table, region.lat, region.lon)
    places = [{"name": e["name"], "x": e["view"][0], "y": e["view"][1], "heading": float(np.degrees(np.arctan2(e["view"][2] - e["view"][0], e["view"][3] - e["view"][1])) % 360)} for e in famous if "view" in e]
    built = {(e["column"], e["row"]) for e in entries}
    places = [p for p in places if (int(np.floor(p["x"] / SIDE)), int(np.floor(-p["y"] / SIDE))) in built]
    first = places[0] if places else {"x": (entries[0]["column"] + 0.5) * SIDE, "y": -(entries[0]["row"] + 0.5) * SIDE, "heading": 0.0}
    scene = {
        "version": package.FORMAT_VERSION, "name": region.name, "label": "、".join(region.areas), "kind": "region", "lat": region.lat, "lon": region.lon,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sea": True,
        "region": {"side": SIDE, "cells": CELLS, "spacing": SPACING, "wide_size": WIDE_SIZE, "wide_spacing": WIDE_SPACING, "view": VIEW, "far_size": FAR_SIZE, "far_spacing": FAR_SPACING,
                   "water_colour": water.tone(colours.get("photos", {}).get("colours", {}))},
        "squares": squares, "landmarks": [{k: v for k, v in e.items() if k != "sources"} for e in famous], "places": places, "spawn": {k: first[k] for k in ("x", "y", "heading")},
        "ground": {"materials": materials}, "photos": {"used": colours.get("photos", {}).get("used", 0)},
        "totals": {"squares": len(squares), "buildings": sum(e["buildings"] for e in entries), "trees": sum(e["trees"] for e in entries)},
    }
    if colours.get("beds"):
        scene["leaves_of_rock"] = colours["beds"]
    rows = [{"source": "Copernicus DEM GLO-30", "license": "Copernicus DEM licence (free)", "credit": "© DLR, © Airbus Defence and Space GmbH, provided under COPERNICUS by the European Union and ESA", "url": "https://registry.opendata.aws/copernicus-dem/"}, *landcover.CREDITS, canopy.CREDIT, osm.CREDIT]
    if houses_taiwan.covers(region.lat, region.lon):
        rows += [elevation_taiwan.CREDIT, houses_taiwan.CREDIT]
    rows += [geology.CREDIT] if "beds" in colours else []
    rows += [source for e in famous for source in e.get("sources", [])]
    package.write_credits(region.folder / "credits.csv", rows, {"cover": 1, "satellite": 1, "map": 1}, None, colours.get("photos") or None)
    (region.folder / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=1), "utf-8")
