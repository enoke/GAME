"""Build one square of a region."""

from __future__ import annotations

import io
import pickle
from functools import lru_cache

import numpy as np
import shapely
from PIL import Image
from scipy import ndimage

from .. import landmarks
from ..colour import encode
from ..geo import Grid
from ..compose import bridges, buildings, falls, ground, planting, roads, skyline, street, terrain, town, walks, water
from ..mesh import Mesh
from ..sources import canopy, houses_taiwan, landcover, osm, osm_extract
from . import CELLS, CORE, MARGIN, SIDE, SPACING, WIDE_SPACING, Region, files, plan as planning
from .sources import heights, use, wide_grid

HALF = SIDE / 2
BEYOND = HALF + 60  # paths are laid out as far as this and then cut at the border, so that both squares bend and crop them in the same way
RESOLUTION = 20.0
REACH = 900.0  # how far a landmark may reach from its position, unless it says so itself


class Builder:
    """Everything that a process needs to build squares."""

    def __init__(self, region: Region, plan: dict | None = None):
        use(region)
        self.region, self.plan = region, plan or planning.load(region)
        self.wide = wide_grid()

    def raw(self, x, y):
        return terrain.sample(self.plan["raw"], self.wide, x, y)

    def famous(self, column: int, row: int) -> list:
        frame, grid = self.region.square(column, row)
        found = []
        for module in landmarks.everything():
            x, y = frame.to_local(*module.POSITION)
            if max(abs(x), abs(y)) < grid.half + getattr(module, "REACH", REACH):
                found.append(module)
        return found

    def features(self, frame, half: float, famous: list, log=print) -> list[dict]:
        found = osm.read(frame, _elements(frame.bounds(half)))
        for landmark in famous:
            if hasattr(landmark, "amend"):
                try:
                    landmark.amend(found)
                except Exception as error:
                    if max(abs(v) for v in frame.to_local(*landmark.POSITION)) < HALF:  # otherwise most of the place lies outside
                        log(f"      {landmark.NAME}: {type(error).__name__}: {error}")
        osm.mark(frame, found)
        return found

    # ------------------------------------------------------------ ground

    def bare(self, frame, grid, famous: list, log=print) -> dict:
        """The ground before any place is levelled for a landmark: relief, water, bridge heads and paths."""
        raw, sea = heights(frame, grid, self.raw)
        if sea.any():
            label, count = ndimage.label(sea)
            large = np.bincount(label.ravel()) * SPACING**2 > 20000
            large[0] = False
            sea = large[label]
        cover, reflect = landcover.classes(frame, grid), landcover.reflectance(frame, grid)
        features = self.features(frame, grid.half, famous, log)
        near = terrain.roughen(raw, grid, RESOLUTION, ground.bareness(reflect))
        cover = ground.doubtful_woods(cover, near, grid)
        local = water.Local(self.plan["water"], grid)
        near, level, wet = water.apply(local, near, grid, sea)
        near = self._heads(near, grid)
        near = terrain.lay_paths(near, grid, features, wet)
        return {"frame": frame, "grid": grid, "near": near, "level": level, "wet": wet, "sea": sea, "cover": cover, "reflect": reflect, "features": features, "water": local}

    def levelled(self, near: np.ndarray, grid, place: dict) -> np.ndarray:
        """The ground with the places that a landmark asked for."""
        move = np.array([place["x"], place["y"]]) - grid.origin
        moved = lambda ring: (np.asarray(ring, float)[:, :2] + move).tolist()
        sites = [site | {"ring": moved(site["ring"]), "keep": [moved(ring) for ring in site.get("keep", ())], "wall": [moved(ring) for ring in site.get("wall", ())]} for site in place["sites"]]
        return terrain.level_sites(near, grid, [s for s in sites if (np.abs(s["ring"]).min(0) < grid.half + s.get("fade", 0.0)).all()])

    def shape(self, column: int, row: int, log=print) -> dict:
        """The ground of a square with its margin, places levelled for landmarks included."""
        frame, grid = self.region.square(column, row)
        famous = self.famous(column, row)
        land = self.bare(frame, grid, famous, log)
        near, wet, level, features = land["near"], land["wet"], land["level"], land["features"]
        places = [place for landmark in famous if (place := self.place(landmark))]
        for place in places:
            move = np.array([place["x"], place["y"]]) - grid.origin
            near = self.levelled(near, grid, place)
            _move_aside(features, place, move)
            features += [f | {"points": (np.asarray(f["points"], float)[:, :2] + move).tolist()} for f in place.get("floors", ())]
        near = bridges.clear(near, grid, self.plan["bridges"], grid.origin)
        dry = wet & (near > level + 0.05)  # filled in for a landmark
        wet, level = wet & ~dry, np.where(dry, water.DRY, level)
        return land | {"near": near, "level": level, "wet": wet, "canopy": canopy.heights(frame, grid, self.region.work / "sources"), "famous": famous, "places": places}

    def place(self, landmark) -> dict | None:
        """Where a landmark needs level ground and trees, worked out beforehand by prepare() in its own frame."""
        path = self.region.work / "ground" / f"{landmark.__name__.rsplit('.', 1)[-1]}_place.pkl"
        if not path.exists():
            return None
        with open(path, "rb") as handle:
            return pickle.load(handle)

    def prepare(self, landmark, before: list = (), log=print) -> None:
        """A landmark may lie across the border of two squares, so what it asks of the land is settled once, for both.

        before: landmarks nearby that have levelled their places already."""
        x, y = (round(v / SPACING) * SPACING for v in self.region.frame.to_local(*landmark.POSITION))
        frame = self.region.frame.moved(x, y)
        place = {"x": x, "y": y, "sites": [], "trees": []}
        if hasattr(landmark, "site") or hasattr(landmark, "trees"):
            reach = getattr(landmark, "REACH", REACH)
            near = [m for m in landmarks.everything() if max(abs(v) for v in frame.to_local(*m.POSITION)) < reach + getattr(m, "REACH", REACH)]
            if hasattr(landmark, "site"):
                grid = Grid(2 * int((reach + 500) / SPACING), SPACING, (x, y))
                land = self.bare(frame, grid, near, lambda text: None)
                features, ground_ = land["features"], land["near"]
                for other in before:
                    done = self.place(other)
                    ground_ = self.levelled(ground_, grid, done)
                    _move_aside(features, done, np.array([done["x"] - x, done["y"] - y]))
                lay = [(f, [list(p) for p in f["points"]]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and "worldgen:aside" not in f["tags"]]
                try:
                    place["sites"] = landmark.site(frame, lambda px, py: terrain.sample(ground_, grid, px, py), features)
                except Exception as error:
                    log(f"      ground of {landmark.NAME}: {type(error).__name__}: {error}")
                place["aside"] = [(f["spot"], old, f["points"]) for f, old in lay if "worldgen:aside" in f["tags"]]
                place["floors"] = [f for f in features if f["kind"] == "worldgen" or "worldgen:court" in f["tags"]]  # what site() settled for the houses, and the squares before their doors
            else:
                features = self.features(frame, reach + 500, near, lambda text: None)
            place["trees"] = _chosen([landmark], frame, features, log)
        path = self.region.work / "ground" / f"{landmark.__name__.rsplit('.', 1)[-1]}_place.pkl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as handle:
            pickle.dump(place, handle)

    def _heads(self, near: np.ndarray, grid) -> np.ndarray:
        """Bring the ground at the ends of a bridge to the height of its deck."""
        move, sites = np.array(grid.origin), []
        for way, z in self.plan["bridges"]:
            for end in (0, -1):
                spot = way.line[end] - move
                if np.abs(spot).max() < grid.half - 40 and abs(z[end] - float(self.raw(*way.line[end]))) < 1.0:
                    ring = np.asarray(shapely.Point(spot).buffer(way.width / 2 + 2, quad_segs=3).exterior.coords)
                    sites.append((ring, float(z[end]) - 0.02))
        if not sites:
            return near
        near = near.copy()
        for ring, z in sites:  # each in its own small window, for a city has thousands
            row, col = grid.index(ring[:, 0], ring[:, 1])
            box = slice(max(int(row.min()) - 6, 0), int(row.max()) + 8), slice(max(int(col.min()) - 6, 0), int(col.max()) + 8)
            gx, gy = np.meshgrid(grid.x()[box[1]], grid.y()[box[0]])
            away = np.hypot(gx - ring[:, 0].mean(), gy - ring[:, 1].mean()) - (np.ptp(ring[:, 0]) / 2)
            t = np.clip(1 - away / 9.0, 0, 1)
            near[box] += (z - near[box]) * (t * t * (3 - 2 * t))
        return near

    # ------------------------------------------------------------ what lies on it

    def look(self, land: dict, usual: dict | None, laid: set = frozenset()) -> tuple[np.ndarray, np.ndarray, list, list]:
        """Shares of the materials and the cleaned satellite picture, plus the buildings of the map and of the survey."""
        frame, grid, features = land["frame"], land["grid"], land["features"]
        landmarks.settle(land["famous"], frame, lambda x, y: terrain.sample(land["near"], grid, x, y), features)
        surveyed = houses_taiwan.features(frame, grid.half) if houses_taiwan.covers(frame.lat, frame.lon) else []
        cover = np.where(land["wet"], landcover.WATER, land["cover"]).astype(np.uint8)
        mapped, others = town.merge(features, surveyed, lambda f: any(_safely(m.replaces, f) for m in land["famous"]))
        reflect = ground.hide_buildings(ground.clear_haze(land["reflect"], cover, usual), grid, mapped + others)
        reflect = np.where(ndimage.binary_dilation(cover == landcover.WATER, iterations=6)[..., None], np.nan, reflect)
        gx, gy = np.meshgrid(grid.x() + grid.origin[0], grid.y() + grid.origin[1])
        town_ = terrain.sample(self.plan["town"], self.wide, gx, gy)  # not a square alone can tell
        ponds = [p for s in land["water"].still for p in shapely.get_parts(s["shape"]) if p.geom_type == "Polygon" and not p.is_empty]
        lakes = land["wet"] & buildings.cover(ponds, grid) if ponds else np.zeros_like(land["wet"])
        share = ground.weights(land["near"], grid, cover, reflect, features, RESOLUTION, town=town_, rice=ground.rice_grows(frame.lat, frame.lon), laid=laid, leaves=land["canopy"], lakes=lakes, tree_line=planting.tree_line(frame.lat, frame.lon))
        falls.bare(share, land["near"], grid, land["water"].falls)
        ground.bed(share, land["wet"] & ~land["sea"] & ~lakes)
        ground.bed(share, lakes, "soil")
        land["tide"] = np.zeros(land["near"].shape, np.float32)
        if land["sea"].any():  # what the tide covers is wet sand and mud, without grass
            flat = land["tide"] = tide_flats(land["near"], land["sea"]) * np.isin(cover, (landcover.BARE, landcover.WETLAND, landcover.WATER, landcover.GRASS, landcover.SHRUB))
            land["cover"] = np.where((flat > 0.5) & (land["cover"] != landcover.WATER), landcover.BARE, land["cover"]).astype(np.uint8)  # nothing is planted there
            loose = [ground.INDEX[k] for k in ("grass", "moss", "soil", "gravel", "scree", "forest")]
            moved = share[loose].sum(0) * flat
            share[loose] *= 1 - flat
            share[ground.INDEX["sand"]] += moved
        return share, reflect, mapped, others

    def sample(self, column: int, row: int) -> tuple:
        land = self.shape(column, row)
        share, reflect, *_ = self.look(land, None)
        pick = (slice(CORE[0].start, CORE[0].stop, 6),) * 2
        return share[(slice(None), *pick)].reshape(share.shape[0], -1), reflect[pick].reshape(-1, 4), land["cover"][pick].ravel()

    def dress(self, column: int, row: int, land: dict, colours: dict, standing: list, log=print, rooms=(), doors=np.zeros((0, 6))) -> dict:
        """Ground materials, roads, buildings, bridges, water and trees. Writes the files of the square.

        standing: (mask, column, row) of the solid parts of every landmark, counted in cells of the region from its centre.
        rooms: outlines of their houses that one can walk into, in metres of the region. doors: theirs, see walks.doorways().
        """
        frame, grid, near, features = land["frame"], land["grid"], land["near"], land["features"]
        replaced = lambda f: any(_safely(m.replaces, f) for m in land["famous"])
        rooms = [r - grid.origin for r in rooms if (np.abs(r - grid.origin).min(0) < BEYOND).all()]
        laid = walks.plan(features, near, grid, land["wet"], walks.settled(land["cover"], grid), replaced, BEYOND, ground.open_green(land["reflect"], land["canopy"]), not ground.rice_grows(land["frame"].lat, land["frame"].lon), land["reflect"],
                          doors[(np.abs(doors[:, :2] - grid.origin) < BEYOND + 30).all(1)] - (*grid.origin, 0, 0, 0, 0), rooms=rooms)
        for lots in (laid.cars, laid.scooters, laid.bikes):
            lots[:] = [lot[(lot[:, :2] >= -HALF).all(1) & (lot[:, :2] < HALF).all(1)] for lot in lots]
        share, reflect, mapped, others = self.look(land, colours["usual"], laid.done)
        urban = walks.urban(land["cover"], grid)
        table = colours["table"]
        below = ground.under_trees(table)
        damp = np.maximum(ground.dampness(near, grid, land["wet"], land["level"], land["water"].falls), 0.7 * land["tide"])
        move = np.array(grid.origin)
        solid = np.zeros(near.shape, bool)
        if standing:
            left, top = round((grid.origin[0] - grid.half) / SPACING), round((-grid.origin[1] - grid.half) / SPACING)
            for mask, first_column, first_row in standing:
                c, r = first_column - left, first_row - top
                a, b = slice(max(r, 0), min(r + mask.shape[0], grid.size)), slice(max(c, 0), min(c + mask.shape[1], grid.size))
                if a.stop > a.start and b.stop > b.start:
                    solid[a, b] |= mask[a.start - r:a.stop - r, b.start - c:b.stop - c]
            others = [h for h, free in zip(others, _outside(others, solid, grid)) if free]

        houses = [h for h in buildings.outlines(mapped, grid.half, replaced) if (lambda m: -HALF <= m.x < HALF and -HALF <= m.y < HALF)(h.shape.centroid)]
        seed = (column + 64) * 1000 + row + 64
        built_up = solid | buildings.mask(houses, grid) | town.outlines_mask(others, grid)
        chosen = [t | {"x": t["x"] + p["x"] - move[0], "y": t["y"] + p["y"] - move[1]} for p in land["places"] for t in p["trees"]]
        chosen = [t for t in chosen if max(abs(t["x"]), abs(t["y"])) < grid.half - 4]
        trees = planting.scatter(near, grid, share, land["cover"], land["reflect"], features, built_up | land["wet"], frame.lat, chosen, frame.lon, land["canopy"], built_up, walks.footways(laid), rooms=rooms)
        crowns = ground.colours(share, reflect, table)
        ground.under_crowns(share, trees, grid, features, near)
        local = ground.colours(share, reflect, below)

        folder, name = self.region.folder, f"{column}_{row}"
        about = {"column": column, "row": row}
        sections = {"height": (np.round(near[CORE] * 32) / 32).astype("<f4"), "control": _coarse(ground.control_map(share))[CORE].astype("<u4")}
        a, b = MARGIN - 1, MARGIN + CELLS
        sections["rim"] = (np.round(np.stack([near[CORE[0], a], near[CORE[0], b], near[a, CORE[1]], near[b, CORE[1]]]) * 32) / 32).astype("<f4")  # what this square takes for the first line of its neighbours in the west, east, north and south, see tools/borders.py
        # Halved channel by channel: with transparency, Pillow would weigh the colours by it.
        halves = [Image.fromarray(v).resize((CELLS // 2, CELLS // 2), Image.BOX) for v in np.moveaxis(ground.tint(local, share, below, grid, damp)[CORE], 2, 0)]
        picture = Image.merge("RGBA", halves)
        sections["tint"] = _packed(picture, 88)

        sheet = water.surface(land["water"], land["level"], land["wet"], land["sea"], grid, CORE, near, land["reflect"])
        if sheet:
            sections |= {f"water.{k}": v for k, v in sheet.items()}
        drops = [f for f in land["water"].falls if -HALF <= f["x"] < HALF and -HALF <= f["y"] < HALF]
        if drops and (curtains := falls.sheets(drops, lambda x, y: terrain.sample(near, grid, x, y), shapely.union_all(land["water"].wide) if land["water"].wide else None)):
            sections |= {f"fall.{k}": v for k, v in curtains[0].items()}
            about["falls"] = curtains[1]
        if land["wet"].any():
            level = np.where(land["wet"], land["level"], water.DRY)[CORE]
            sections["level"] = level.reshape(CELLS // 4, 4, CELLS // 4, 4).max((1, 3)).astype("<f4")
        lines = roads.lines(features, HALF)
        strips = roads.build(lines, near, grid, HALF, land["wet"], urban, [p.shape for p in laid.pieces if walks.CARS <= p.style < walks.RUNNING])
        if strips:
            strips["vertex"] = walks.lift(strips["vertex"], strips["index"], near, grid)
            lanes = walks.tiles({k: v for k, v in strips.items() if k != "index"}, strips["index"])
            sections |= {f"road.{tile}.{k}": v for tile, parts in lanes.items() for k, v in parts.items()}
            about["roads"] = list(lanes)
        sheets, ramps = walks.build(laid, near, grid, land["wet"], HALF)
        if sheets:
            sections |= {f"walk.{tile}.{k}": v for tile, parts in sheets.items() for k, v in parts.items()}
            about["walks"] = list(sheets)
        if ramps is not None:
            sections["ramps"] = ramps

        models = Mesh()
        if houses:
            models = buildings.build(houses, near, grid)
        wet_level = np.where(land["wet"], land["level"], -np.inf)
        cell = lambda x, y: tuple(np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
        under = lambda x, y: np.maximum(terrain.sample(near, grid, x, y), wet_level[cell(np.asarray(x), np.asarray(y))])
        marks = roads_mask(features, grid)
        decks = Mesh()
        for way, z in self.plan["bridges"]:
            if (np.abs(way.line - move).min(0) < HALF + 5).all() and not replaced(way.item):
                bridges.piece(decks, way, z, under, HALF, tuple(move), lambda x, y: bool(marks[cell(np.asarray(x), np.asarray(y))]))
        for key, mesh in (("houses", models), ("bridges", decks)):
            target = folder / "squares" / f"{name}_{key}.glb"
            if mesh.triangles:
                target.parent.mkdir(parents=True, exist_ok=True)
                mesh.write(target, 512.0, lambda x, y: terrain.sample(near, grid, x, y))
                about[key] = target.name
            else:
                target.unlink(missing_ok=True)

        crowd = town.build(others, near, grid, features, HALF)
        far = [*([crowd["far"]] if crowd else []), *([_large(houses, near, grid)] if houses else [])]
        if far:
            sections |= skyline.instances(np.concatenate(far), HALF, 512.0, move)
        if crowd:
            for (c, r), part in crowd["parts"].items():
                sections |= {f"town.{c}_{r}.{k}": v for k, v in part.items()}
            about["parts"] = [f"{c}_{r}" for c, r in crowd["parts"]]
            sections |= _solid(crowd["solid"])
            about["buildings"] = crowd["count"]

        walled = solid | land["wet"] | buildings.mask(houses, grid, 1.0) | town.outlines_mask(others, grid, 0)
        kerb = town.streets(features, grid)[0]
        furniture = [street.place(lines, near, grid, HALF, walled, kerb, urban, seed, features), street.lanterns(features, lines, near, grid, HALF, walled, kerb), street.park(laid.cars, laid.scooters, near, grid, seed, laid.bikes), street.rentals(features, lines, near, grid, HALF, walled, kerb, seed), street.stops(features, lines, near, grid, HALF, seed), street.rails(features, near, grid, HALF, planting.tree_line(frame.lat, frame.lon))]
        furniture = [street.off_paths(f, walks.footways(laid), near, kerb, grid) for f in furniture]
        sections |= {f"street.{kind}": np.concatenate([f[kind] for f in furniture if kind in f]).astype("<f4") for kind in sorted({k for f in furniture for k in f})}
        if sheets or strips or houses or others:
            sections["borders"] = _distances(walks.borders(laid, features + others, HALF, rooms))
        size = files.write(folder / "squares" / f"{name}.land", sections, about)

        inside = (np.abs(trees["x"]) < HALF - 0.01) & (np.abs(trees["y"]) < HALF - 0.01)
        trees = {k: v[inside] for k, v in trees.items()}
        listing = planting.write(folder / "squares" / f"{name}.wood", planting.tiles(trees, HALF))

        top = np.where(land["wet"], land["level"], near)[CORE]
        step = int(WIDE_SPACING / SPACING)
        coarse = top[::step, ::step]  # exactly the ground at these places, so that near and far land meet without a gap
        seen = land["reflect"][..., :3]  # from far away roofs have the colours that the satellite saw
        roofs = (town.outlines_mask(others, grid, 0) | buildings.mask(houses, grid)) & np.isfinite(seen).all(2)
        view = np.where(roofs[..., None], np.clip(seen, 0.03, 0.6), crowns)
        view = np.where(land["wet"][..., None], _water_colour(land["reflect"], land["wet"]), view)[CORE]
        view = view.reshape(CELLS // 4, 4, CELLS // 4, 4, 3).mean((1, 3))
        damp = land["wet"][CORE].reshape(CELLS // 4, 4, CELLS // 4, 4).mean((1, 3))
        patch = self.region.work / "patches" / f"{name}.npz"
        patch.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(patch, height=coarse.astype(np.float32), colour=encode(view), wet=np.round(damp * 255).astype(np.uint8))
        return {"column": column, "row": row, "woods": listing, "low": float(near[CORE].min()), "high": float(near[CORE].max()), "buildings": len(houses) + about.get("buildings", 0),
                "trees": len(trees["x"]), "bytes": size, **{k: about[k] for k in ("houses", "bridges") if k in about}}


# ---------------------------------------------------------------- helpers

def tide_flats(height: np.ndarray, sea: np.ndarray) -> np.ndarray:
    """0 to 1 where the sea comes and goes: level ground up to 2 m above it, as far as no dike stands between."""
    n = 4
    rows, cols = (v // n * n for v in height.shape)
    pool = lambda field: field[:rows, :cols].reshape(rows // n, n, cols // n, n).max((1, 3))
    crest, water = pool(height), pool(sea)
    low = ndimage.binary_propagation(water, mask=water | (crest < 2.1), structure=np.ones((3, 3)))
    low &= ndimage.binary_dilation(water, iterations=int(1600 / SPACING / n))
    reach = np.zeros(height.shape, np.float32)
    reach[:rows, :cols] = ndimage.gaussian_filter(low.astype(np.float32), 0.8).repeat(n, 0).repeat(n, 1)
    return reach * np.clip((2.1 - height) / 0.5, 0, 1)


@lru_cache(6)
def _cell_elements(cell) -> list[dict]:
    path = osm_extract._path(cell)
    return osm_extract._load(path) if path.exists() else []


def _elements(bounds) -> list[dict]:
    """The same as osm_extract.elements, but squares side by side share what was read."""
    west, south, east, north = bounds
    low, high = osm_extract._cell(south, west), osm_extract._cell(north, east)
    found = {(e["type"], e["id"]): e for r in range(low[0], high[0] + 1) for c in range(low[1], high[1] + 1) for e in _cell_elements((r, c))}
    return [e for e in found.values() if e["box"][0] <= east and e["box"][2] >= west and e["box"][1] <= north and e["box"][3] >= south]


def _move_aside(features: list[dict], place: dict, move: np.ndarray) -> None:
    """Ways that a landmark has moved away from its houses lie there in every square."""
    for spot, old, new in place.get("aside", ()):
        for f in features:  # several ways may begin at one spot
            if f["spot"] == spot and f["kind"] == "highway" and len(f["points"]) == len(old) and np.allclose(np.array(f["points"])[:, :2], np.array(old)[:, :2] + move, atol=0.05):
                f["points"] = [[p[0] + move[0], p[1] + move[1], *p[2:]] for p in new]
                f["tags"]["worldgen:aside"] = "yes"


def _safely(test, feature) -> bool:
    try:
        return bool(test(feature))
    except Exception:
        return False


def _outside(houses: list[dict], solid: np.ndarray, grid) -> list[bool]:
    """False for houses that stand mostly where a landmark is."""
    result = []
    for house in houses:
        p = np.asarray(house["points"], float)
        spots = np.vstack([p, p.mean(0, keepdims=True), (p + p.mean(0)) / 2])
        row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(spots[:, 0], spots[:, 1]))
        result.append(solid[row, col].mean() < 0.4)
    return result


def _coarse(control: np.ndarray) -> np.ndarray:
    """Sixteen steps between two materials are enough for the eye and take half the room."""
    blend = (control >> 14) & 0xFF
    return (control & ~np.uint32(0xFF << 14)) | (((blend + 8) // 17 * 17) << 14).astype(np.uint32)


def _packed(picture: Image.Image, quality: int) -> bytes:
    out = io.BytesIO()
    picture.save(out, "WEBP", quality=quality, method=3)
    return out.getvalue()


def _distances(picture: Image.Image) -> bytes:
    """In steps of 6 cm, but without the loss that photographs bear: it moved edges by half a metre."""
    out = io.BytesIO()
    Image.fromarray((np.asarray(picture) // 4 * 4 + 2).astype(np.uint8)).save(out, "WEBP", lossless=True, quality=60, method=4)
    return out.getvalue()


def _water_colour(reflect: np.ndarray, wet: np.ndarray) -> np.ndarray:
    colour = np.where(np.isfinite(reflect[..., :3]), reflect[..., :3], np.array([0.02, 0.035, 0.035], np.float32))
    return colour


def _chosen(famous: list, frame, features: list[dict], log) -> list[dict]:
    from ..compose.package import chosen_trees

    return chosen_trees(famous, frame, features, log)


def roads_mask(features: list[dict], grid) -> np.ndarray:
    """Where cars drive or trains run on the ground."""
    from PIL import ImageDraw

    sheet = Image.new("1", (grid.size, grid.size))
    pen = ImageDraw.Draw(sheet)
    for item in features:
        if roads.is_road(item):
            row, col = grid.index(*np.asarray(item["points"], float).T)
            pen.line(list(zip(col.tolist(), row.tolist())), fill=1, width=max(1, round((ground.road_width(item) + 2) / grid.spacing)))
    return np.asarray(sheet)


def _large(houses: list, height: np.ndarray, grid) -> np.ndarray:
    """The buildings of the map in the same form as town.build() gives for all others."""
    rows = []
    for house in houses:
        ring = np.asarray(house.shape.oriented_envelope.exterior.coords)[:4]
        a, b = ring[1] - ring[0], ring[2] - ring[1]
        la, lb = float(np.hypot(*a)), float(np.hypot(*b))
        if min(la, lb) < 1:
            continue
        ground_at = float(terrain.sample(height, grid, *ring.mean(0)))
        tone = 0.24 + 0.2 * (house.seed % 97) / 97
        rows.append([*ring.mean(0), la * 0.48, lb * 0.48, *(a / la), ground_at + house.low - (0.5 if house.low < 1 else 0), ground_at + (house.high or 9.0), tone, tone * 0.95, tone * 0.87, 0.23, 0.22, 0.21])
    return np.array(rows, np.float32).reshape(-1, 14)


def _solid(triangles: np.ndarray, cell: float = 64.0) -> dict[str, np.ndarray]:
    """Triangles to walk against, sorted by cells of 64 m, with the start of every cell."""
    count = int(SIDE / cell)
    middle = triangles[:, :, [0, 2]].mean(1)
    which = np.clip(np.floor((middle + HALF) / cell).astype(int), 0, count - 1)
    code = which[:, 1] * count + which[:, 0]
    order = np.argsort(code, kind="stable")
    starts = np.concatenate([[0], np.cumsum(np.bincount(code, minlength=count * count))]).astype("<i4")
    return {"solid": (np.round(triangles[order] * 32) / 32).astype("<f4"), "solid.starts": starts}
