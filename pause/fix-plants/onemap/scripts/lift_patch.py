"""lift_patch.py ROOT [apply]: at the border of two squares roads and paths are lifted over the ground by what both sides need, not each by its own."""
import sys
from pathlib import Path
root = Path(sys.argv[1]) / "worldgen"; files = {}
def swap(name, *pairs):
    t = files.get(name) or (root / name).read_text("utf-8")
    for old, new in pairs:
        assert t.count(old) == 1, (name, t.count(old), old)
        t = t.replace(old, new)
    files[name] = t
swap("compose/walks.py",
("""    for piece in plan_.pieces if half is None else _within(plan_.pieces, half):
""", """    own = plan_.pieces if half is None else list(_within(plan_.pieces, half))
    for piece in own:
"""),
("""    data = {k: np.concatenate(v) for k, v in heap.parts.items()}
    game =""", """    count = sum(map(len, heap.parts["vertex"]))
    if half is not None:  # what the next square lays at the border counts for the height there
        rim = shapely.box(-half - 4, -half - 4, half + 4, half + 4).difference(shapely.box(-half, -half, half, half))
        for piece in plan_.pieces:
            if not (piece.steps or piece.style == RUNNING and piece.line is not None) and piece.shape.intersects(rim):
                for part in _parts(shapely.intersection(piece.shape, rim, grid_size=CENTIMETRE)):
                    if part.area > 0.01:
                        _sheet(heap, replace(piece, shape=part), ground)
    data = {k: np.concatenate(v) for k, v in heap.parts.items()}
    game ="""),
("""    return tiles({**data, "vertex": lift(vertex, np.arange(len(vertex)), height, grid)}), game(""", """    data["vertex"] = lift(vertex, np.arange(len(vertex)), height, grid)
    return tiles({k: v[:count] for k, v in data.items()}), game("""))
swap("compose/roads.py",
("urban: np.ndarray | None = None, lots=()) ->", "urban: np.ndarray | None = None, lots=(), beyond: float = 0.0) ->"),
("""    lots are parking places with a floor of their own: lanes that lead over one end at its edge.
""", """    lots are parking places with a floor of their own: lanes that lead over one end at its edge.
    beyond: so many metres of the next squares are drawn as well, and "mine" tells for every triangle whether it lies in this one.
"""),
("""            parts["index"].append(np.concatenate([np.column_stack([i + a, i + a + 1, i + b + 1]), np.column_stack([i + a, i + b + 1, i + b])]) + count)
""", """            parts["index"].append(np.concatenate([np.column_stack([i + a, i + a + 1, i + b + 1]), np.column_stack([i + a, i + b + 1, i + b])]) + count)
            parts["mine"].append(np.tile((np.abs(middle[i]) < limit).all(1), 2))
"""),
("""        i = np.nonzero((np.abs(middle) < limit).all(1))[0]
""", """        i = np.nonzero((np.abs(middle) < limit + beyond).all(1))[0]
"""),
(""""index": index.reshape(-1).astype("<i4")}""", """"index": index.reshape(-1).astype("<i4")} | ({"mine": data["mine"]} if beyond else {})"""))
swap("region/square.py",
("""        strips = roads.build(lines, near, grid, HALF, land["wet"], urban, [p.shape for p in laid.pieces if walks.CARS <= p.style < walks.RUNNING])
        if strips:
""", """        strips = roads.build(lines, near, grid, HALF, land["wet"], urban, [p.shape for p in laid.pieces if walks.CARS <= p.style < walks.RUNNING], beyond=8.0)
        if strips:
            mine = np.repeat(strips.pop("mine"), 3)
"""),
("""if k != "index"}, strips["index"])
""", """if k != "index"}, strips["index"][mine])
"""))
if "apply" in sys.argv:
    for name, t in files.items(): (root / name).write_text(t, "utf-8", newline="\n")
print("fits", sorted(files))
