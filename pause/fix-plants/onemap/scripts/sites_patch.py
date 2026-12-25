"""Landmarks of a region ask the finished ground where to stand, as they do in a scene of their own. sites_patch.py ROOT [apply]"""
import sys
from pathlib import Path

ROOT, APPLY = Path(sys.argv[1]), "apply" in sys.argv
EDITS = {
    "worldgen/region/square.py": [
        ('''    def shape(self, column: int, row: int, log=print) -> dict:
        """The ground of a square with its margin: relief, water, paths, bridge heads and places levelled for landmarks."""
        frame, grid = self.region.square(column, row)
        raw, sea = heights(frame, grid)
''', '''    def bare(self, frame, grid, famous: list, log=print) -> dict:
        """The ground before any place is levelled for a landmark: relief, water, bridge heads and paths."""
        raw, sea = heights(frame, grid)
'''),
        ('''        famous = self.famous(column, row)
        features = self.features(frame, grid.half, famous, log)
        near = terrain.roughen''', '''        features = self.features(frame, grid.half, famous, log)
        near = terrain.roughen'''),
        ('''        near = terrain.lay_paths(near, grid, features, wet)
        east, north = grid.origin
        places = [place for landmark in famous if (place := self.place(landmark))]
        for place in places:
            move = np.array([place["x"] - east, place["y"] - north])
            moved = lambda ring: (np.asarray(ring, float)[:, :2] + move).tolist()
            sites = [site | {"ring": moved(site["ring"]), "keep": [moved(ring) for ring in site.get("keep", ())]} for site in place["sites"]]
            near = terrain.level_sites(near, grid, [s for s in sites if (np.abs(s["ring"]).min(0) < grid.half + s.get("fade", 0.0)).all()])
            features += [f | {"points": (np.asarray(f["points"], float)[:, :2] + move).tolist()} for f in place.get("floors", ())]
''', '''        near = terrain.lay_paths(near, grid, features, wet)
        return {"frame": frame, "grid": grid, "near": near, "level": level, "wet": wet, "sea": sea, "cover": cover, "reflect": reflect, "features": features, "water": local}

    def levelled(self, near: np.ndarray, grid, place: dict) -> np.ndarray:
        """The ground with the places that a landmark asked for."""
        move = np.array([place["x"], place["y"]]) - grid.origin
        moved = lambda ring: (np.asarray(ring, float)[:, :2] + move).tolist()
        sites = [site | {"ring": moved(site["ring"]), "keep": [moved(ring) for ring in site.get("keep", ())]} for site in place["sites"]]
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
            features += [f | {"points": (np.asarray(f["points"], float)[:, :2] + move).tolist()} for f in place.get("floors", ())]
'''),
        ('''        return {"frame": frame, "grid": grid, "near": near, "level": level, "wet": wet, "sea": sea, "cover": cover, "reflect": reflect, "canopy": canopy.heights(frame, grid, self.region.work / "sources"), "famous": famous, "places": places, "features": features, "water": local}
''', '''        return land | {"near": near, "level": level, "wet": wet, "canopy": canopy.heights(frame, grid, self.region.work / "sources"), "famous": famous, "places": places}
'''),
        ('''    def prepare(self, landmark, log=print) -> None:
        """A landmark may lie across the border of two squares, so what it asks of the land is settled once, for both."""
''', '''    def prepare(self, landmark, before: list = (), log=print) -> None:
        """A landmark may lie across the border of two squares, so what it asks of the land is settled once, for both.

        before: landmarks nearby that have levelled their places already."""
'''),
        ('''            features = self.features(frame, reach + 500, near, lambda text: None)
            if hasattr(landmark, "site"):
                try:
                    place["sites"] = landmark.site(frame, lambda px, py: self.raw(np.asarray(px) + x, np.asarray(py) + y), features)
''', '''            if hasattr(landmark, "site"):
                grid = Grid(2 * int((reach + 500) / SPACING), SPACING, (x, y))
                land = self.bare(frame, grid, near, lambda text: None)
                features, ground_ = land["features"], land["near"]
                for other in before:
                    ground_ = self.levelled(ground_, grid, self.place(other))
                try:
                    place["sites"] = landmark.site(frame, lambda px, py: terrain.sample(ground_, grid, px, py), features)
'''),
        ('''and the squares before their doors
''', '''and the squares before their doors
            else:
                features = self.features(frame, reach + 500, near, lambda text: None)
'''),
        ('''from ..colour import encode
''', '''from ..colour import encode
from ..geo import Grid
'''),
    ],
    "worldgen/region/build.py": [
        ('''def _prepare(name: str) -> list[str]:
    messages = []
    _builder.prepare(next(m for m in landmarks.everything() if m.__name__.rsplit(".", 1)[-1] == name), messages.append)
    return messages
''', '''def _prepare(job: tuple[str, list[str]]) -> list[str]:
    messages, (name, before) = [], job
    known = {m.__name__.rsplit(".", 1)[-1]: m for m in landmarks.everything()}
    _builder.prepare(known[name], [known[k] for k in before], messages.append)
    return messages


def _rounds(region: Region, close: list[str]) -> list[list[tuple[str, list[str]]]]:
    """Landmarks with those nearby that come before them, as in a scene. A round waits until the one before it is done."""
    shaping, rounds, turn = {}, [], {}
    for module in landmarks.everything():
        key = module.__name__.rsplit(".", 1)[-1]
        spot, reach = np.array(region.frame.to_local(*module.POSITION)), getattr(module, "REACH", REACH)
        if key in close:
            before = [k for k, (other, far) in shaping.items() if np.abs(spot - other).max() < reach + far]
            turn[key] = max((turn[k] + 1 for k in before if k in turn), default=0)
            if turn[key] == len(rounds):
                rounds.append([])
            rounds[turn[key]].append((key, before))
        if hasattr(module, "site") and (key in close or (region.work / "ground" / f"{key}_place.pkl").exists()):
            shaping[key] = spot, reach
    return rounds
'''),
        ('''    for messages in pool.map(_prepare, close):
        for message in messages:
            say(message)
''', '''    for jobs in _rounds(region, close):
        for messages in pool.map(_prepare, jobs):
            for message in messages:
                say(message)
'''),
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
