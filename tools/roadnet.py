"""roadnet.py REGION X,Y: which squares of a region can be reached by road from a place (x east, y north, in metres of the region)?

Takes the roads from the same map as the builder, with what the landmarks change in it. A way counts where the game has it:
on a finished square, not in a tunnel, over water only on a bridge that was planned. Prints every square whose roads are
cut off, with the way to the closest road that is not, and why. Writes them to data/regions/REGION/roadnet.json.
"""
import json
import pickle
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import coo_array
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from worldgen.compose.bridges import is_bridge
from worldgen.region import SIDE, WIDE_HALF, Region, plan as planning
from worldgen.sources import osm_extract

FOOT = {"footway", "path", "steps", "pedestrian", "cycleway", "bridleway", "track", "corridor", "platform", "construction", "proposed"}


def ways(region: Region) -> list[dict]:
    """Roads and paths of the whole region, read one part after the other to save memory."""
    west, south, east, north = region.frame.bounds(WIDE_HALF - 100)
    low, high = osm_extract._cell(south, west), osm_extract._cell(north, east)
    found = {}
    for path in (osm_extract._path((r, c)) for r in range(low[0], high[0] + 1) for c in range(low[1], high[1] + 1)):
        if path.exists():
            for kind, number, features in planning._cell((path, region.frame)):
                found[kind, number] = features
    features = planning.amend(region, [f for part in found.values() for f in part])
    return [f for f in features if f["kind"] == "highway" and f["shape"] != "point" and len(f["points"]) > 1]


def main(name: str, start: tuple[float, float]) -> None:
    region = Region.load(name)
    built = {tuple(int(v) for v in p.stem.split("_")) for p in (region.folder / "squares").glob("*.land")}
    with open(region.work / "plan.pkl", "rb") as handle:  # written by worldgen/region/plan.py
        spans = {tuple(np.round([*way.line[0], *way.line[-1]]).astype(int)) for way, _ in pickle.load(handle)["bridges"]}
    numbers, places, rows = {}, [], []

    def node(p) -> int:
        key = round(p[0] * 10), round(p[1] * 10)
        if key not in numbers:
            numbers[key] = len(places)
            places.append((p[0], p[1]))
        return numbers[key]

    why = []
    for way in ways(region):
        line = np.asarray(way["points"], float)[:, :2]
        tunnel = way["tags"].get("tunnel", "no") != "no"
        missing = is_bridge(way) and np.hypot(*np.diff(line, axis=0).T).sum() > 4 and tuple(np.round([*line[0], *line[-1]]).astype(int)) not in spans
        reason = "tunnel" if tunnel else "bridge without a plan" if missing else ""
        foot = way["type"] in FOOT and not (way["type"] == "track" and way["tags"].get("surface") in ("asphalt", "concrete", "paved"))  # some forest roads are
        for a, b in zip(line, line[1:]):
            middle, long = (a + b) / 2, float(np.hypot(*(b - a)))
            inside = (int(np.floor(middle[0] / SIDE)), int(np.floor(-middle[1] / SIDE))) in built
            rows.append((node(a), node(b), long, foot))
            why.append(reason if inside else "outside")
    places, rows, why = np.array(places), np.array(rows), np.array(why)
    first, second, long, foot = rows[:, 0].astype(int), rows[:, 1].astype(int), rows[:, 2], rows[:, 3] > 0
    road, open_way = ~foot & np.isin(why, ("", "tunnel", "bridge without a plan")), why == ""
    net = lambda use: connected_components(coo_array((np.ones(use.sum()), (first[use], second[use])), (len(places),) * 2), directed=False)[1]
    kinds = {"by car": road & open_way, "on foot": open_way, "with tunnels": why != "outside"}
    parts = {k: net(use) for k, use in kinds.items()}
    on_road = np.unique(np.concatenate([first[kinds["by car"]], second[kinds["by car"]]]))
    home = int(on_road[np.hypot(*(places[on_road] - start).T).argmin()])
    print(f"{len(built)} squares, {long[road & (why != 'outside')].sum() / 1000:,.0f} km of roads and {long[foot & (why != 'outside')].sum() / 1000:,.0f} km of paths in them; start at {np.round(places[home], 1).tolist()}")
    for k, label in parts.items():
        use = road & (kinds[k] if k != "by car" else open_way)
        reached = label[first] == label[home]
        print(f"{k:13s} {long[use & reached].sum() / 1000:,.0f} km of roads reached, {long[use & ~reached].sum() / 1000:,.0f} km not")

    # Every square with a road: what part of it hangs together with the start
    square = np.floor(np.column_stack([places[first, 0] + places[second, 0], -(places[first, 1] + places[second, 1])]) / 2 / SIDE).astype(int)
    total, reached = defaultdict(float), {k: defaultdict(float) for k in parts}
    for i in np.flatnonzero(road & (why != "outside")):
        key = tuple(square[i].tolist())
        total[key] += long[i]
        for k, label in parts.items():
            reached[k][key] += long[i] * (label[first[i]] == label[home] and kinds[k][i])
    empty = sorted(built - set(total))
    whole = [k for k in total if reached["by car"][k] > 0.5]
    print(f"squares with a road: {len(total)}, reached by car {len(whole)}, on foot {sum(reached['on foot'][k] > 0.5 for k in total)}, only with tunnels {sum(reached['with tunnels'][k] > 0.5 >= reached['on foot'][k] for k in total)}; without any road {len(empty)}")

    # What is cut off, piece by piece, and how far it is to what is not
    label, use = parts["by car"], kinds["by car"]
    main_nodes = on_road[label[on_road] == label[home]]
    tree = cKDTree(places[main_nodes])
    length = np.bincount(label[first[use]], weights=long[use], minlength=label.max() + 1)
    cut = []
    ways_out = defaultdict(set)
    for i in np.flatnonzero(road & (why != "") | foot | (why == "outside")):
        a, b = label[first[i]], label[second[i]]
        if a != b or why[i] not in ("", "outside"):
            for one in (a, b):
                ways_out[one].add(why[i] or "path")
    for number in np.argsort(-length):
        if length[number] < 200 or number == label[home]:
            continue
        nodes = on_road[label[on_road] == number]
        away, which = tree.query(places[nodes])
        k = int(away.argmin())
        at = places[nodes[k]]
        cut.append({"km": round(float(length[number]) / 1000, 2), "at": np.round(at, 1).tolist(), "square": np.floor(np.array([at[0], -at[1]]) / SIDE).astype(int).tolist(), "to_next_road": round(float(away[k]), 1),
                    "next_road": np.round(places[main_nodes[which[k]]], 1).tolist(), "leads_on_by": sorted(ways_out[number]), "on_foot": bool(parts["on foot"][nodes[0]] == parts["on foot"][home])})
    reasons = Counter("/".join(c["leads_on_by"]) or "nothing" for c in cut)
    print(f"{len(cut)} pieces of more than 200 m are cut off for a car, {sum(c['km'] for c in cut):.0f} km, {sum(not c['on_foot'] for c in cut)} of them on foot as well. They lead on by: {dict(reasons)}")
    for c in cut[:25]:
        print("  ", json.dumps(c, ensure_ascii=False))
    missed = [{"square": list(k), "km": round(total[k] / 1000, 2), "on_foot": bool(reached["on foot"][k] > 0.5), "with_tunnels": bool(reached["with tunnels"][k] > 0.5)} for k in sorted(total) if reached["by car"][k] <= 0.5]
    print(f"squares whose roads cannot be reached by car: {json.dumps(missed)}")
    graph = coo_array((np.maximum(long[use], 0.01), (first[use], second[use])), (len(places),) * 2)
    far = dijkstra(graph.tocsr(), directed=False, indices=home)
    print(f"longest way by road from the start: {far[np.isfinite(far)].max() / 1000:.0f} km")
    out = region.work / "roadnet.json"
    out.write_text(json.dumps({"cut": cut, "squares": missed, "without_road": [list(k) for k in empty]}, ensure_ascii=False, indent=0), "utf-8")
    print(out)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1], tuple(float(v) for v in sys.argv[2].split(",")))
