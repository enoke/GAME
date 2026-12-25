"""One look for one thing, in whatever scene or square it stands. unify.py ROOT [apply]: without apply it only checks that all places are found."""
import sys
from pathlib import Path

ROOT, APPLY = Path(sys.argv[1]), "apply" in sys.argv
EDITS = {
    "worldgen/sources/osm.py": [
        ('''def read(frame: LocalFrame, elements: list[dict]) -> list[dict]:
    """Map elements as features in local metres."""
''', '''def spot(lat: float, lon: float) -> list[float]:
    """Where a thing begins, in hundred thousandths of a degree (about a metre). What is left to chance hangs on it, so a thing looks the same in every scene and square."""
    return [round(lon * 1e5, 1), round(lat * 1e5, 1)]


def mark(frame: LocalFrame, features: list[dict]) -> None:
    """The same for what landmarks have added to the map in local metres."""
    bare = [f for f in features if "spot" not in f and len(f["points"])]
    if bare:
        lat, lon = frame.to_latlon(*np.array([f["points"][0][:2] for f in bare], float).T)
        for item, a, b in zip(bare, lat, lon):
            item["spot"] = [round(v) for v in spot(a, b)]


def read(frame: LocalFrame, elements: list[dict]) -> list[dict]:
    """Map elements as features in local metres."""
'''),
        ('''"tags": tags, "points": points, **({"holes": holes} if holes else {})})
    return features''', '''"tags": tags, "points": points, "spot": spot(**{k: next(node for node in nodes if node)[k] for k in ("lat", "lon")}), **({"holes": holes} if holes else {})})
    return features'''),
    ],
    "worldgen/sources/houses_taiwan.py": [
        ('''        x, y = frame.to_local(data["points"][:, 1] * 1e-7 + cell[0] * CELL, data["points"][:, 0] * 1e-7 + cell[1] * CELL)
''', '''        lat, lon = data["points"][:, 1] * 1e-7 + cell[0] * CELL, data["points"][:, 0] * 1e-7 + cell[1] * CELL
        x, y = frame.to_local(lat, lon)
'''),
        ('''"tags": tags, "points": rings[0], **''', '''"tags": tags, "points": rings[0], "spot": spot(float(lat[ring_at[house_at[i]]]), float(lon[ring_at[house_at[i]]])), **'''),
    ],
    "worldgen/compose/buildings.py": [
        ('''zlib.crc32(repr(item["points"][0]).encode())''', '''zlib.crc32(repr(item.get("spot", item["points"][0])).encode())'''),
    ],
    "worldgen/compose/town.py": [
        ('''zlib.crc32(repr(item["points"][0]).encode())''', '''zlib.crc32(repr(item.get("spot", item["points"][0])).encode())'''),
        ('''    seed = ((np.abs(np.round((middle + grid.origin) * 10)).astype(np.int64) * (73856093, 19349663)).sum(1) % 1000003) / 1000003.0
''', '''    begin = np.array([h.get("spot", at) for h, at in zip(houses, (middle + grid.origin).tolist())])
    seed = ((np.abs(np.round(begin * 10)).astype(np.int64) * (73856093, 19349663)).sum(1) % 1000003) / 1000003.0
'''),
    ],
    "worldgen/compose/roads.py": [
        ('''abs(item["points"][0][0] * 7.31 + item["points"][-1][1] * 3.17) % 1.0''', '''_dice(item)[0]'''),
        ('''        dice = np.random.default_rng([int(abs(v) * 10) for v in (*item["points"][0][:2], *item["points"][-1][:2])]).random(int(run[-1] / 64) + 1)[(run / 64).astype(int)]
''', '''        dice = _dice(item, int(run[-1] / 64) + 1)[(run / 64).astype(int)]
'''),
        ('''def _stand(item: dict,''', '''def _dice(item: dict, count: int = 1) -> np.ndarray:
    """Numbers from 0 to 1 that belong to one road in every scene and square."""
    return np.random.default_rng([int(abs(v) * 10) for v in item.get("spot", item["points"][0][:2])]).random(count)


def _stand(item: dict,'''),
    ],
    "worldgen/compose/walks.py": [
        ('''def _floor(x: float, y: float, choice=TOWN_FLOORS, apart: float = 170.0) -> int:
    """Neighbouring paths are laid with the same stones. apart: metres from which on they are no neighbours."""
''', '''def _spot(item: dict, x: float, y: float) -> tuple[float, float]:
    """What the chance of a path hangs on: its place on the map, which is the same in every scene and square."""
    return tuple(item.get("spot", (round(x), round(y))))


def _floor(x: float, y: float, choice=TOWN_FLOORS, apart: float = 170.0) -> int:
    """Neighbouring paths are laid with the same stones. apart: metres from which on they are no neighbours."""
'''),
        ('''def _style(item: dict, lived: float, x: float, y: float) -> int | None:
    """What a path or square is laid with. None: it stays bare ground."""
    surface = item["tags"].get("surface", "")
''', '''def _style(item: dict, lived: float, x: float, y: float) -> int | None:
    """What a path or square is laid with. None: it stays bare ground."""
    surface, (x, y) = item["tags"].get("surface", ""), _spot(item, x, y)
'''),
        ('''_dice(round(x), round(y), 3) < 0.7''', '''_dice(x, y, 3) < 0.7'''),
        ('''        around, seed = float(ground.at(lived, x, y)), _dice(round(x), round(y))
''', '''        around, spot = float(ground.at(lived, x, y)), _spot(item, x, y)
        seed = _dice(*spot)
'''),
        ('''style, bands = _floor(x, y, DOOR_FLOORS, 1.0), (short / max(1, round(short / 3.8)), 1.0 + int(2.99 * _dice(round(x), round(y), 5)))''', '''style, bands = _floor(*spot, DOOR_FLOORS, 1.0), (short / max(1, round(short / 3.8)), 1.0 + int(2.99 * _dice(*spot, 5)))'''),
        ('''        style = _style(item, float(ground.at(lived, x, y)), x, y)
''', '''        style, spot = _style(item, float(ground.at(lived, x, y)), x, y), _spot(item, x, y)
'''),
        ('''_floor(x, y, PARK_FLOORS)''', '''_floor(*spot, PARK_FLOORS)'''),
        ('''0.85 + 0.45 * _dice(round(x), round(y), 1))''', '''0.85 + 0.45 * _dice(*spot, 1))'''),
        ('''strips.append(Piece(style, shape, _dice(round(x), round(y), 2), 0.045''', '''strips.append(Piece(style, shape, _dice(*spot, 2), 0.045'''),
    ],
    "worldgen/compose/package.py": [
        ('''            landmark.amend(found.get("map", []))
''', '''            landmark.amend(found.get("map", []))
    osm.mark(frame, found.get("map", []))
'''),
        ('''                pass  # it lies half outside the map
    chosen = ''', '''                pass  # it lies half outside the map
    osm.mark(frame, features)
    chosen = '''),
    ],
    "worldgen/region/square.py": [
        ('''                        log(f"      {landmark.NAME}: {type(error).__name__}: {error}")
        return found
''', '''                        log(f"      {landmark.NAME}: {type(error).__name__}: {error}")
        osm.mark(frame, found)
        return found
'''),
    ],
    "worldgen/compose/terrain.py": [
        ('''    # Most streets are nearly flat and need one round only.
    hilly = [k for k in range(len(lines)) if np.ptp(level[stops[k]:stops[k + 1]]) > 2]
    for blur, chosen in ((5, range(len(lines))), (2, hilly), (2, hilly)):  # later rounds settle crossings and hairpins, where paths pull at each other
        for k in chosen:
''', '''    for blur in (5, 2, 2):  # later rounds settle crossings and hairpins, where paths pull at each other. Flat streets too: whether one is flat, two squares may see differently
        for k in range(len(lines)):
'''),
    ],
}
for name, edits in EDITS.items():
    path = ROOT / name
    text = raw = path.read_bytes().decode("utf-8")
    ending = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    for old, new in edits:
        assert text.count(old) == 1, f"{name}: {text.count(old)} times: {old[:80]!r}"
        text = text.replace(old, new)
    if name.endswith("houses_taiwan.py") and "import spot" not in text:
        old = next(line for line in text.split("\n") if line.startswith("from .. import") or line.startswith("from ..geo"))
        text = text.replace(old + "\n", old + "\nfrom .osm import spot\n", 1)
    if APPLY:
        path.write_bytes(text.replace("\n", ending).encode("utf-8"))
    print("ok", name)
