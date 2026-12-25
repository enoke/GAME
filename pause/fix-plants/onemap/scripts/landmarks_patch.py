"""Landmarks that gave places in metres of the campus scene. landmarks_patch.py ROOT [apply]"""
import sys
from pathlib import Path

ROOT, APPLY = Path(sys.argv[1]), "apply" in sys.argv
EDITS = {
    "worldgen/landmarks/nycu/__init__.py": [
        ('''    K.redraw(features)
''', '''    shift = planting.shift(features)  # amend() is not told where the scene lies on the earth
    shift = np.zeros(2) if shift is None else shift
    K.redraw(features, shift)
'''),
        ('''"points": [[100.0, -453.0], [128.0, -453.0], [128.0, -471.0], [100.0, -471.0], [100.0, -453.0]], "holes"''', '''"points": (np.array([[100.0, -453.0], [128.0, -453.0], [128.0, -471.0], [100.0, -471.0], [100.0, -453.0]]) + shift).tolist(), "holes"'''),
        ('''    planting.mark(features)
''', '''    planting.mark(features)
    waters.claim(features, PONDS)
'''),
        ('''            face, start, end = blocks.planter(P.area(f))
            result += [{"species": "hedge", "x": float(x), "y": float(y), "height": 1.15, "turn": float(np.arctan2(face.u[1], face.u[0]))} for x, y in (face.at(s, 0.68) for s in np.arange(start + 0.6, end - 0.3, 0.9))]
''', '''            face, start, end = blocks.planter(translate(P.area(f), *-move))
            result += [{"species": "hedge", "x": float(x + move[0]), "y": float(y + move[1]), "height": 1.15, "turn": float(np.arctan2(face.u[1], face.u[0]))} for x, y in (face.at(s, 0.68) for s in np.arange(start + 0.6, end - 0.3, 0.9))]
'''),
        ('''    turn, result = np.random.default_rng(7), []
    built = ''', '''    turn, result, move = np.random.default_rng(7), [], planting.shift(features)
    built = '''),
        ('''from shapely.ops import unary_union
''', '''from shapely.affinity import translate
from shapely.ops import unary_union
'''),
        ('''            result += auditorium.hedges()
''', '''            result += [t | {"x": t["x"] + float(move[0]), "y": t["y"] + float(move[1])} for t in auditorium.hedges()]
'''),
    ],
    "worldgen/landmarks/nycu/planting.py": [
        ('''def _shift(features: list[dict]) -> np.ndarray | None:
''', '''def shift(features: list[dict]) -> np.ndarray | None:
    """How far the campus lies from its place in the scene of its own."""
'''),
        ('''    shift = _shift(features)
    for ring in CLEAR if shift is not None else ():
        features.append({"kind": "worldgen", "type": "clearing", "shape": "area", "points": (np.array(ring + ring[:1], float) + shift).tolist()''', '''    move = shift(features)
    for ring in CLEAR if move is not None else ():
        features.append({"kind": "worldgen", "type": "clearing", "shape": "area", "points": (np.array(ring + ring[:1], float) + move).tolist()'''),
        ('''    shift, turn, result = _shift(features), np.random.default_rng(31), []
    if shift is None:
''', '''    move, turn, result = shift(features), np.random.default_rng(31), []
    if move is None:
'''),
        ('''        x, y = np.array((x, y)) + shift
''', '''        x, y = np.array((x, y)) + move
'''),
        ('''"x": float(x + shift[0]), "y": float(y + shift[1]), "height": high, "court": True''', '''"x": float(x + move[0]), "y": float(y + move[1]), "height": high, "court": True'''),
    ],
}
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
