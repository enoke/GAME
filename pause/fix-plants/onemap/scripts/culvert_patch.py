"""A brook runs through a pipe where a road crosses it and the map knows no bridge. usage: culvert_patch.py ROOT [apply]"""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "worldgen/compose/water.py"
text = path.read_text(encoding="utf-8")
for old, new in (
    ("from . import falls as waterfalls\n", "from . import falls as waterfalls, roads\nfrom .bridges import is_bridge\nfrom .ground import road_width\n"),
    ('''        course["lost"] = ndimage.binary_dilation(off, iterations=1)
''', '''        course["lost"] = ndimage.binary_dilation(off, iterations=1)
    _lay_pipes(courses, features)
'''),
    ('''    wide_tree = shapely.STRtree(wide) if wide else None
''', '''    pools = [(part, *told) for (_, *told), parts in zip(pools, _dams([p[0] for p in pools], features)) for part in parts]
    wide = [part for parts in _dams(wide, features) for part in parts]
    wide_tree = shapely.STRtree(wide) if wide else None
'''),
    ('''def _lake_level(shape, ''', '''def _dams(shapes: list, ways: list[dict]) -> list[list]:
    """A road through a pond or a broad river for which the map draws no bridge lies on a dam. Returns what is left of each water."""
    strips = [LineString(np.asarray(f["points"], float)[:, :2]).buffer(road_width(f) / 2 + 1.5) for f in ways if roads.is_road(f) and f["tags"].get("ford", "no") == "no"]
    if not strips:
        return [[shape] for shape in shapes]
    tree, result = shapely.STRtree(strips), []
    for shape in shapes:
        near = tree.query(shape, predicate="intersects")
        left = shape.difference(shapely.union_all([strips[k] for k in near])) if len(near) else shape
        result.append([p for p in shapely.get_parts(left) if p.geom_type == "Polygon" and p.area > 60])
    return result


def _lay_pipes(courses: list[dict], features: list[dict]) -> None:
    """Where a road or a paved path crosses running water and the map draws no bridge, the water runs through a pipe below it."""
    ways = [f for f in features if roads.is_road(f) or f["kind"] == "highway" and f["type"] in PAVED and f["shape"] == "line" and len(f["points"]) > 1 and f["tags"].get("tunnel", "no") == "no" and not is_bridge(f)]
    ways = [f for f in ways if f["tags"].get("ford", "no") == "no"]
    if not ways:
        return
    tree = shapely.STRtree([LineString(np.asarray(f["points"], float)[:, :2]).buffer(max(road_width(f), 5.0 * (f["kind"] == "railway")) / 2, cap_style="flat") for f in ways])
    for course in courses:
        path = course["path"]
        run = np.linspace(0, len(path) - 1, (len(path) - 1) * int(STEP) + 1)  # about a metre
        spots = np.column_stack([np.interp(run, np.arange(len(path)), path[:, k]) for k in (0, 1)])
        below = np.zeros(len(run), bool)
        below[tree.query(shapely.points(spots), predicate="intersects")[0]] = True
        turns = np.flatnonzero(np.diff(np.pad(below.astype(np.int8), 1)))
        room = (course["width"] / 2 + 2.5) / STEP  # the bed ends in a half circle in front of the pipe
        course["pipes"] = pipes = []
        for a, b in zip(turns[::2], turns[1::2]):
            start, end = run[a] - room, run[b - 1] + room
            if pipes and start - pipes[-1][1] < 4 / STEP:  # no hole of a metre or two between a road and the footpath beside it
                start = pipes.pop()[0]
            pipes.append((start, end))


def _lake_level(shape, '''),
    ('''    return np.interp(run, np.arange(len(course["path"])), course["lost"].astype(float)) > 0.01 if "lost" in course else np.zeros(len(run), bool)
''', '''    """Where a course runs under ground."""
    gone = np.interp(run, np.arange(len(course["path"])), course["lost"].astype(float)) > 0.01 if "lost" in course else np.zeros(len(run), bool)
    for start, end in course.get("pipes", ()):
        gone |= (run >= start) & (run <= end)
    return gone
'''),
    ("SHEET = 4  # cells", 'PAVED = ("footway", "cycleway", "pedestrian")  # a trail in the hills goes through the water\nSHEET = 4  # cells'),
):
    assert text.count(old) == 1, old[:80]
    text = text.replace(old, new)
if "apply" in sys.argv:
    path.write_text(text, encoding="utf-8", newline="\n")
print("fits")
