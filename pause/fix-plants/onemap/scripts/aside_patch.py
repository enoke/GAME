"""Ways that a landmark moves away from its houses (fix-ground, third round): the squares move them as well."""
import sys
from pathlib import Path
root = Path(sys.argv[1])
path = root / "worldgen/region/square.py"
text = path.read_text("utf-8")
edits = [
('''                try:
                    place["sites"] = landmark.site(''', '''                lay = [(f, [list(p) for p in f["points"]]) for f in features if f["kind"] == "highway" and f["shape"] == "line" and "worldgen:aside" not in f["tags"]]
                try:
                    place["sites"] = landmark.site('''),
('''            near = self.levelled(near, grid, place)
            features += [f | {"points"''', '''            near = self.levelled(near, grid, place)
            _move_aside(features, place, move)
            features += [f | {"points"'''),
('''                    ground_ = self.levelled(ground_, grid, self.place(other))
''', '''                    done = self.place(other)
                    ground_ = self.levelled(ground_, grid, done)
                    _move_aside(features, done, np.array([done["x"] - x, done["y"] - y]))
'''),
('''                place["floors"] = [''', '''                place["aside"] = [(f["spot"], old, f["points"]) for f, old in lay if "worldgen:aside" in f["tags"]]
                place["floors"] = ['''),
('''def _safely(''', '''def _move_aside(features: list[dict], place: dict, move: np.ndarray) -> None:
    """Ways that a landmark has moved away from its houses lie there in every square."""
    for spot, old, new in place.get("aside", ()):
        for f in features:  # several ways may begin at one spot
            if f["spot"] == spot and f["kind"] == "highway" and len(f["points"]) == len(old) and np.allclose(np.array(f["points"])[:, :2], np.array(old)[:, :2] + move, atol=0.05):
                f["points"] = [[p[0] + move[0], p[1] + move[1], *p[2:]] for p in new]
                f["tags"]["worldgen:aside"] = "yes"


def _safely('''),
]
for old, new in edits:
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)
path.write_text(text, "utf-8", newline="\n")
