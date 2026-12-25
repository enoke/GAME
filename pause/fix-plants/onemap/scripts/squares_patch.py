"""Rules that only squares of a region need. squares_patch.py ROOT [apply]"""
import sys
from pathlib import Path

ROOT, APPLY = Path(sys.argv[1]), "apply" in sys.argv
EDITS = {
    "worldgen/compose/walks.py": [
        ('''def build(plan_: Plan, height: np.ndarray, grid: Grid, wet: np.ndarray) -> tuple[dict, np.ndarray | None]:
    """The sheets by tiles, {"column_row": {vertex, place, look, index}} in the axes of the game, and the triangles to walk on where there are steps."""
    ground, heap, ramps = _Ground(height, grid, wet), _Heap(), []
    for piece in plan_.pieces:
''', '''def _within(pieces: list[Piece], half: float):
    """The parts of all sheets that lie in a square. Stairs and running tracks stay whole and belong to the square of their middle."""
    edge = box(-half, -half, half, half)
    for piece in pieces:
        if piece.steps or piece.style == RUNNING and piece.line is not None:
            x, y = piece.shape.centroid.coords[0]
            if -half <= x < half and -half <= y < half:
                yield piece
        elif piece.shape.within(edge):
            yield piece
        else:
            yield from (replace(piece, shape=p) for p in _parts(shapely.intersection(piece.shape, edge, grid_size=CENTIMETRE)) if p.area > 0.01)


def build(plan_: Plan, height: np.ndarray, grid: Grid, wet: np.ndarray, half: float | None = None) -> tuple[dict, np.ndarray | None]:
    """The sheets by tiles, {"column_row": {vertex, place, look, index}} in the axes of the game, and the triangles to walk on where there are steps.

    half: metres from the middle to the border of a square, where the next one goes on with the same sheet."""
    ground, heap, ramps = _Ground(height, grid, wet), _Heap(), []
    for piece in plan_.pieces if half is None else _within(plan_.pieces, half):
'''),
    ],
    "worldgen/region/square.py": [
        ('''HALF = SIDE / 2
''', '''HALF = SIDE / 2
BEYOND = HALF + 60  # paths are laid out as far as this and then cut at the border, so that both squares bend and crop them in the same way
'''),
        ('''        rooms = [r - grid.origin for r in rooms if (np.abs(r - grid.origin).min(0) < HALF).all()]
''', '''        rooms = [r - grid.origin for r in rooms if (np.abs(r - grid.origin).min(0) < BEYOND).all()]
'''),
        ('''walks.settled(land["cover"], grid), replaced, HALF, ground.open_green''', '''walks.settled(land["cover"], grid), replaced, BEYOND, ground.open_green'''),
        ('''doors[(np.abs(doors[:, :2] - grid.origin) < HALF + 30).all(1)]''', '''doors[(np.abs(doors[:, :2] - grid.origin) < BEYOND + 30).all(1)]'''),
        ('''rooms=rooms)
        share, reflect''', '''rooms=rooms)
        for lots in (laid.cars, laid.scooters, laid.bikes):
            lots[:] = [lot[(lot[:, :2] >= -HALF).all(1) & (lot[:, :2] < HALF).all(1)] for lot in lots]
        share, reflect'''),
        ('''walks.build(laid, near, grid, land["wet"])''', '''walks.build(laid, near, grid, land["wet"], HALF)'''),
        ('''        near = terrain.roughen(raw, grid, RESOLUTION, ground.bareness(reflect))
''', '''        near = terrain.roughen(raw, grid, RESOLUTION, ground.bareness(reflect))
        cover = ground.doubtful_woods(cover, near, grid)
'''),
        ('''        share, reflect, mapped, others, urban = self.look(land, colours["usual"], laid.done)
''', '''        share, reflect, mapped, others = self.look(land, colours["usual"], laid.done)
        urban = walks.urban(land["cover"], grid)
'''),
        ('''        return share, reflect, mapped, others, urban
''', '''        return share, reflect, mapped, others
'''),
        ('''-> tuple[np.ndarray, np.ndarray, list, list, np.ndarray]:
        """Shares of the materials and the cleaned satellite picture, plus the buildings of the map and of the survey, and how much of a town this is."""
''', '''-> tuple[np.ndarray, np.ndarray, list, list]:
        """Shares of the materials and the cleaned satellite picture, plus the buildings of the map and of the survey."""
'''),
        ('''        urban = terrain.sample(self.plan["town"], self.wide, gx, gy)
''', '''        town_ = terrain.sample(self.plan["town"], self.wide, gx, gy)  # not a square alone can tell
'''),
        ('''features, RESOLUTION, town=urban, rice''', '''features, RESOLUTION, town=town_, rice'''),
        ('''built_up, walks.footways(laid))
''', '''built_up, walks.footways(laid), rooms=rooms)
'''),
        ('''        strips = roads.build(lines, near, grid, HALF, land["wet"], urban)
        if strips:
            strips["vertex"] = walks.lift(strips["vertex"], strips["index"], near, grid)
            sections |= {f"road.{k}": v for k, v in strips.items()}
''', '''        strips = roads.build(lines, near, grid, HALF, land["wet"], urban, [p.shape for p in laid.pieces if walks.CARS <= p.style < walks.RUNNING])
        if strips:
            strips["vertex"] = walks.lift(strips["vertex"], strips["index"], near, grid)
            lanes = walks.tiles({k: v for k, v in strips.items() if k != "index"}, strips["index"])
            sections |= {f"road.{tile}.{k}": v for tile, parts in lanes.items() for k, v in parts.items()}
            about["roads"] = list(lanes)
'''),
    ],
}
EDITS["worldgen/landmarks/nthu/lake.py"] = [
    ('''            if f["tags"].get("name") in (WALK, HEART, STRAIT, RED) or np.hypot(*(middle - spot(np.mean(PIER, axis=0)))) < 4:
                f["tags"][own] = "nthu"
''', '''            if f["tags"].get("name") in (WALK, HEART, STRAIT, RED) or np.hypot(*(middle - spot(np.mean(PIER, axis=0)))) < 4:
                f["tags"][own] = "nthu"
    claim(features, PONDS, spot)


def claim(features: list[dict], known: dict, spot=lambda p: np.asarray(p, float)) -> None:
    """Mark the small ponds that get their water here, so that a region leaves them out of its own waters."""
    for f in features:
        if f["type"] == "water" and f["shape"] == "area":
            middle = np.array(Polygon([p[:2] for p in f["points"]]).centroid.coords[0])
            if f["tags"].get("name") in known or any(isinstance(k, tuple) and np.hypot(*(middle - spot(k))) < 6 for k in known):
                f["tags"][POND] = "yes"
'''),
    ('''DUCKWEED = ''', '''POND = "worldgen:pond"
DUCKWEED = '''),
]
EDITS["worldgen/region/plan.py"] = [
    ('''    waters = water.plan(features, height, fall=True)
''', '''    waters = water.plan([f for f in features if "worldgen:pond" not in f["tags"]], height, fall=True)  # those have their water from a landmark
'''),
]
for name, edits in EDITS.items():
    path = ROOT / name
    text = path.read_bytes().decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    for old, new in edits:
        assert text.count(old) == 1, f"{name}: {text.count(old)} times: {old[:80]!r}"
        text = text.replace(old, new)
    if APPLY:
        path.write_bytes(text.replace("\n", ending).encode("utf-8"))
    print("ok", name)
