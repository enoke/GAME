"""Lakes of a region like those of a scene: level, depth and colour. usage: lakes_patch.py ROOT [apply]   (the game part only where ROOT/godot exists)"""
import sys
from pathlib import Path

root, todo = Path(sys.argv[1]), []


def change(name, *pairs):
    path = root / name
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old[:90])
        text = text.replace(old, new)
    todo.append((path, text))


head = (root / "worldgen/compose/water.py").read_text(encoding="utf-8")
line = next(l for l in head.splitlines() if l.startswith("from .terrain import"))
change("worldgen/compose/water.py",
    (line + "\n", "from .lakes import SMALLEST\n" + line + "\n"),
    ('''        still.append({"shape": shape, "name": name, "level": float(told) if told else _lake_level(shape, height(spots[:, 0], spots[:, 1]), height), "deepest": float(np.clip(np.sqrt(shape.area) / 12, 0.9, 9.0))})
''', '''        lake = shape.area >= SMALLEST  # with the bed that lakes.py gives it
        still.append({"shape": shape, "name": name, "area": shape.area, "level": float(told) if told else _lake_level(shape, height(spots[:, 0], spots[:, 1]), height),
                      "deepest": 1.5 + 0.65 * float(np.sqrt(shape.area / 1e4)) if lake else float(np.clip(np.sqrt(shape.area) / 12, 0.9, 5.0)), "slope": SHORE_SLOPE if lake else 0.16})
'''),
    ('''    return float(np.percentile(ground, 50 if shape.area > 2e4 else 20)) - 0.2
''', '''    if shape.area >= SMALLEST and np.subtract(*np.percentile(ground, (90, 10))) < 0.9:
        return float(np.median(ground))  # as level as this is only the water itself
    return float(np.percentile(ground, 50 if shape.area > 2e4 else 20)) - 0.2
'''),
    ('''_mask(pool["shape"], grid), pool["level"], pool["deepest"], 0.16, spacing, cut=not walled)''', '''_mask(pool["shape"], grid), pool["level"], pool["deepest"], pool["slope"], spacing, cut=not walled)'''),
    ('''def surface(local: Local, level: np.ndarray, wet: np.ndarray, sea: np.ndarray | None, grid: Grid, core: tuple, height: np.ndarray | None = None) -> dict[str, np.ndarray] | None:
    """The sheet of water over the middle of a square as triangles: position (game axes), foam and flow.

    height: the ground with its beds. With it, no water reaches out into the air beside a waterfall.
    """
''', '''def _tones(local: Local, reflect: np.ndarray, grid: Grid, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """What the satellite saw in lakes and ponds: four times red, green and blue, then 1 for other water, 0.5 for the mud of a pond and 0 for a lake.

    It is spread over some 60 metres. Two squares see the same around their border, so a lake has no seam there."""
    result, pools = np.ones((len(x), 4), "<f4"), [p for p in local.still if not p["shape"].is_empty]
    if not pools:
        return result
    row, col = (np.clip(np.rint(v).astype(int), 0, grid.size - 1) for v in grid.index(x, y))
    calm = _mask(shapely.union_all([p["shape"] for p in pools]), grid)
    n, ends = 8, grid.size // 8 * 8
    seen = calm & np.isfinite(reflect[..., :3]).all(2)
    weight = seen * np.where(ndimage.binary_erosion(calm, iterations=5), 1.0, 0.002)  # the shore is mixed into the pixels at the edge
    pool = lambda field: ndimage.gaussian_filter(field[:ends, :ends].reshape(ends // n, n, ends // n, n).sum((1, 3)), 60 / grid.spacing / n, mode="constant")
    total = pool(weight)
    at = np.minimum(row // n, ends // n - 1), np.minimum(col // n, ends // n - 1)
    known = total[at] > 1e-6
    for k, usual in enumerate((0.012, 0.035, 0.036)):
        mean = pool(weight * np.where(seen, np.clip(reflect[..., k], 0.004, 0.2), 0))
        result[:, k] = 4 * np.where(known, mean[at] / np.maximum(total[at], 1e-6), usual)
    around = lambda shapes: ndimage.binary_dilation(_mask(shapely.union_all(shapes), grid), iterations=2 * SHEET)[row, col] if shapes else np.zeros(len(x), bool)
    small = around([p["shape"] for p in pools if p["area"] < MUDDY])
    result[:, 3] = np.where(small, 0.5, np.where(around([p["shape"] for p in pools]), 0.0, 1.0))
    return result


def surface(local: Local, level: np.ndarray, wet: np.ndarray, sea: np.ndarray | None, grid: Grid, core: tuple, height: np.ndarray | None = None, reflect: np.ndarray | None = None) -> dict[str, np.ndarray] | None:
    """The sheet of water over the middle of a square as triangles: position (game axes), foam and flow.

    height: the ground with its beds. With it, no water reaches out into the air beside a waterfall.
    reflect: the satellite picture, for the colour of lakes and ponds.
    """
'''),
    ('''            "flow": np.concatenate(flow)[used].astype("<f4"), "index": index.reshape(-1).astype("<i4")}
''', '''            "flow": np.concatenate(flow)[used].astype("<f4"), "index": index.reshape(-1).astype("<i4"), **({} if reflect is None else {"tone": _tones(local, reflect, grid, v[:, 0], v[:, 1])})}
'''),
)
constant = next(l for l in head.splitlines() if l.startswith("BANK = "))
path, text = todo.pop()
assert text.count(constant + "\n") == 1
text = text.replace(constant + "\n", constant + "\nMUDDY = 60000.0  # square metres; the bed of a smaller water is lost within half a metre\n").replace("from .lakes import SMALLEST\n", "from .lakes import SHORE_SLOPE, SMALLEST\n")
todo.append((path, text))
change("worldgen/region/square.py", ('land["sea"], grid, CORE, near)\n        if sheet:', 'land["sea"], grid, CORE, near, land["reflect"])\n        if sheet:'))
if (root / "godot").exists():
    change("godot/shaders/water.gdshaderinc",
        ("void see_water(vec3 eye, float deep, float dice,", "// tone: the colour of deep water as seen from space, linear. mud: how quickly the bed disappears, per metre.\nvoid see_water(vec3 eye, float deep, vec3 tone, float mud, float dice,"),
        ("	vec3 hue = max(water_colour - 0.008, vec3(0.002));\n	vec3 lose = murk * pow(", "	vec3 hue = max(tone - 0.008, vec3(0.002));\n	vec3 lose = mud * pow("))
    change("godot/shaders/lake.gdshader", ("see_water(eye, deep, dice,", "see_water(eye, deep, water_colour, murk, dice,"))
    change("godot/shaders/river.gdshader",
        ("// Ponds, rivers and the sea of a region. UV.x: how white the water is, UV2: its speed along x and z in metres per second.\n", "// Ponds, rivers and the sea of a region. UV.x: how white the water is, UV2: its speed along x and z in metres per second.\n// COLOR: what the satellite saw in a lake, see _tones() in worldgen/compose/water.py; white where that is not known.\n"),
        ("varying vec2 flow;\n", "varying vec2 flow;\nvarying vec4 lake;\n"),
        ("	flow = UV2;\n", "	flow = UV2;\n	lake = COLOR;\n"),
        ("	see_water(eye, deep, dice,", "	float running = smoothstep(0.55, 0.95, lake.a);\n	vec3 tone = mix(lake.rgb * 0.25, water_colour, running);\n	float mud = mix((0.35 + 14.0 * dot(tone, vec3(0.2, 0.7, 0.1))) * mix(1.0, 3.0, min(lake.a * 2.0, 1.0)), murk, running);  // as in lakes.gd\n	see_water(eye, deep, tone, mud, dice,"))
    change("godot/scripts/region_world.gd",
        ('''		result.water = file.sheet("water", {Mesh.ARRAY_TEX_UV: "foam", Mesh.ARRAY_TEX_UV2: "flow"})
''', '''		var lists := {Mesh.ARRAY_TEX_UV: "foam", Mesh.ARRAY_TEX_UV2: "flow"}
		if file.has("water.tone"):
			lists[Mesh.ARRAY_COLOR] = "tone"
		result.water = file.sheet("water", lists)
'''))
if "apply" in sys.argv:
    for path, text in todo:
        path.write_text(text, encoding="utf-8", newline="\n")
print("fits:", *[p.name for p, _ in todo])
