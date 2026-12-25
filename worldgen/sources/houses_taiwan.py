"""Every building of Taiwan with its outline, height and structure, from the national 3D map.

The National Land Surveying and Mapping Center serves one I3S scene layer per county, free and without
registration. Only the leaves of its tree are read, without their pictures, and each leaf is turned into
outlines once. The result is kept by cells of 0.05 degrees in data/maps/houses.
"""

from __future__ import annotations

import gzip
import json
import struct
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from functools import lru_cache

import numpy as np
import requests
import shapely
import urllib3
from scipy.spatial import cKDTree

from ..config import MAPS_DIR, USER_AGENT
from ..geo import LocalFrame
from .osm import spot

SERVICES = "https://i3s.nlsc.gov.tw/i3s/Service"
CREDIT = {"source": "三維建物模型 (I3S)", "license": "free public web service", "credit": "內政部國土測繪中心", "url": "https://3dmaps.nlsc.gov.tw/"}
CELL = 0.05
FOLDER = MAPS_DIR / "houses"
STRUCTURE = "f_4"
BATCH = 48
# Codes of the 1:1000 topographic map.
MATERIAL = {"B": "brick", "M": "metal", "T": "metal", "W": "wood", "S": "steel", "R": "concrete"}


def _session() -> requests.Session:
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    session.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=16, max_retries=requests.adapters.Retry(total=4, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))))
    return session


def _layers(session) -> list[dict]:
    """The best layer of every county, with its extent. Where terraces are split into single houses, that one is taken.

    The split layers leave out whole map sheets, so the address of the unsplit one is kept as well, as "rest".
    """
    path = FOLDER / "layers.json"
    if path.exists():
        return json.loads(path.read_text("utf-8"))
    split, whole = {}, {}
    for entry in session.get(SERVICES, timeout=40).json()["LAYERS"]["BUILDING"]:
        if "分棟" in entry["Name"] or "建物模型" in entry["Name"]:
            (split if "分棟" in entry["Name"] else whole)[entry["Name"].strip()[:3]] = entry["Url"]
    layers = []
    for county in whole | split:
        url, rest = split.get(county, whole.get(county)), whole.get(county) if county in split else None
        try:
            extents = [session.get(u, timeout=40).json()["store"]["extent"] for u in (url, rest) if u]
            layers.append({"county": county, "url": url, "rest": rest, "extent": [min(e[0] for e in extents), min(e[1] for e in extents), max(e[2] for e in extents), max(e[3] for e in extents)]})
        except (requests.RequestException, KeyError, ValueError):
            continue
    FOLDER.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(layers, ensure_ascii=False, indent=1), "utf-8")
    return layers


def _tree(session, url: str) -> list[list]:
    """All leaves of a layer: number, centre and radius."""
    path = FOLDER / f"tree_{url.rsplit('/', 1)[-1]}.json.gz"
    if path.exists():
        with gzip.open(path, "rt") as handle:
            return json.load(handle)
    size = int(session.get(url, timeout=40).json()["nodePages"]["nodesPerPage"])

    def page(number: int) -> list:
        reply = session.get(f"{url}/nodepages/{number}", timeout=40)
        return [] if reply.status_code == 404 else reply.json().get("nodes", [])

    leaves, number = [], 0
    with ThreadPoolExecutor(8) as pool:
        while True:
            pages = list(pool.map(page, range(number, number + 64)))
            leaves += [[n["mesh"]["geometry"]["resource"], *n["obb"]["center"], max(n["obb"]["halfSize"])] for p in pages for n in p if not n.get("children") and "mesh" in n]
            number += 64
            if len(pages[-1]) < size:
                break
    with gzip.open(path, "wt") as handle:
        json.dump(leaves, handle)
    return leaves


def _words(raw: bytes) -> list[str]:
    count = struct.unpack_from("<I", raw)[0]
    sizes = np.frombuffer(raw, "<u4", count, 8).astype(int)
    stops = np.concatenate([[0], np.cumsum(sizes)]) + 8 + 4 * count
    return [raw[a:b].rstrip(b"\0").decode("utf-8", "replace") for a, b in zip(stops, stops[1:])]


def _border(corner: np.ndarray) -> shapely.Polygon | None:
    """The outline of triangles that share whole edges: what is left when every edge met from both sides is dropped."""
    points = np.rint(corner * 100).astype(int).tolist()
    edges = set()
    for a, b, c in points:
        a, b, c = tuple(a), tuple(b), tuple(c)
        turn = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if turn == 0:
            continue
        for edge in ((a, b), (b, c), (c, a)) if turn > 0 else ((b, a), (c, b), (a, c)):
            if edge in edges:
                return None
            if edge[::-1] in edges:
                edges.remove(edge[::-1])
            else:
                edges.add(edge)
    ahead = dict(edges)
    if len(ahead) != len(edges) or not ahead:  # two outlines touch in a point
        return None
    rings = []
    while ahead:
        first, spot = ahead.popitem()
        ring = [first]
        while spot != first:
            ring.append(spot)
            spot = ahead.pop(spot, None)
            if spot is None:
                return None
        rings.append(np.array(ring, float) / 100)
    size = [float(np.dot(r[:, 0], np.roll(r[:, 1], -1)) - np.dot(r[:, 1], np.roll(r[:, 0], -1))) for r in rings]
    if sum(s > 0 for s in size) != 1:
        return None
    outer = int(np.argmax(size))
    return shapely.Polygon(rings[outer], [r for i, r in enumerate(rings) if i != outer and len(r) > 2])


def outlines(triangles: np.ndarray) -> tuple[float, list[tuple]]:
    """Foot of a building and its roofs as (top, polygon), from triangles in metres. Shape (n, 3, 3), z up."""
    foot = float(triangles[..., 2].min())
    cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    size = np.linalg.norm(cross, axis=1)
    level = triangles[..., 2].mean(1)
    roof = (np.abs(cross[:, 2]) > 0.6 * size) & (size > 1e-4) & (level > foot + 0.5)
    if not roof.any():
        return foot, []
    corner, level, area = triangles[roof], level[roof], np.abs(cross[roof, 2])
    # One flat roof is the rule. A model with steps gets one outline per step.
    main = float(np.average(level, weights=area))
    if area[np.abs(level - main) < 1.0].sum() > 0.85 * area.sum():
        group = np.zeros(len(level), int)
    else:
        group = np.rint((level - foot) / 3.0).astype(int)
    result = []
    for g in np.unique(group):
        mine = group == g
        shape = _border(corner[mine][..., :2])
        if shape is None or not shape.is_valid:
            pieces = shapely.polygons(np.round(corner[mine][..., :2], 2))
            try:
                shape = shapely.union_all(pieces, grid_size=0.02)
            except shapely.errors.GEOSException:  # slivers that vanish on the fine grid
                shape = shapely.union_all(shapely.buffer(pieces, 0.02, join_style="mitre")).buffer(-0.02, join_style="mitre")
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type == "Polygon" and part.area > 3:
                result.append((float(np.average(level[mine], weights=area[mine])), part.simplify(0.1)))
    return foot, result


def _digest(lon: float, lat: float, height: float, body: bytes, structure: bytes) -> list[tuple]:
    """Buildings of one leaf: (structure, foot, top, [rings in degrees])."""
    count, buildings = struct.unpack_from("<II", body)
    place = np.frombuffer(body, "<f4", count * 3, 8).reshape(-1, 3).astype(np.float64)
    ranges = np.frombuffer(body, "<u4", buildings * 2, len(body) - buildings * 8).reshape(-1, 2)
    scale = np.array([111319.49 * np.cos(np.radians(lat)), 110574.0 + 1120 * np.sin(np.radians(lat)) ** 2, 1.0])
    corner = (place * scale).reshape(-1, 3, 3)
    structure = _words(structure)
    result = []
    for i, (first, last) in enumerate(ranges):
        if last < first:
            continue
        foot, roofs = outlines(corner[first:last + 1])
        for top, shape in roofs:
            rings = [np.asarray(r.coords)[:-1] / scale[:2] + (lon, lat) for r in (shape.exterior, *shape.interiors) if len(r.coords) > 3]
            result.append((structure[i][:1] if i < len(structure) else "", foot + height, top + height, rings))
    return result


_shared: urllib3.PoolManager | None = None


def _batch(url: str, leaves: list) -> list[tuple]:
    """Download and work out some leaves. Runs in a process of its own, because handling thousands of small answers is work too."""
    global _shared
    _shared = _shared or urllib3.PoolManager(8, maxsize=8, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"}, timeout=60,
                                             retries=urllib3.Retry(total=4, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504)))

    def get(leaf):
        body = _shared.request("GET", f"{url}/nodes/{leaf[0]}/geometries/0")
        kind = _shared.request("GET", f"{url}/nodes/{leaf[0]}/attributes/{STRUCTURE}/0")
        return (*leaf[1:4], body.data, kind.data if kind.status == 200 else b"\0" * 8) if body.status == 200 else None

    with ThreadPoolExecutor(6) as pool:
        return [house for job in pool.map(get, leaves) if job for house in _digest(*job)]


def _path(cell: tuple):
    return FOLDER / f"{cell[0]}_{cell[1]}.npz"


def _cells(bounds) -> list[tuple]:
    west, south, east, north = (int(np.floor(v / CELL + 1e-9)) for v in bounds)
    return [(row, column) for row in range(south, north + 1) for column in range(west, east + 1)]


def _write(cell: tuple, found: list[tuple]) -> None:
    rings = [ring for house in found for ring in house[3]]
    points = np.concatenate(rings) if rings else np.zeros((0, 2))
    np.savez_compressed(_path(cell), points=np.rint((points - (cell[1] * CELL, cell[0] * CELL)) * 1e7).astype(np.int32), lengths=np.array([len(r) for r in rings], np.int32),
                        rings=np.array([len(h[3]) for h in found], np.int16), kind=np.array([h[0][:1] for h in found], "U1"),
                        foot=np.array([h[1] for h in found], np.float32), top=np.array([h[2] for h in found], np.float32))


def _home(house: tuple) -> tuple:
    lon, lat = house[3][0].mean(0)
    return int(np.floor(lat / CELL)), int(np.floor(lon / CELL))


def _fetch(url: str, leaves: list, log):
    with ProcessPoolExecutor(4) as workers:
        jobs, count = [workers.submit(_batch, url, leaves[i:i + BATCH]) for i in range(0, len(leaves), BATCH)], 0
        for number, job in enumerate(as_completed(jobs)):
            count += len(job.result())
            yield from job.result()
            if number % 100 == 99 or number == len(jobs) - 1:
                log(f"      {min((number + 1) * BATCH, len(leaves)):,} blocks, {count:,} buildings")


def complete(url: str, known: list, others: list, found: dict[tuple, list], log=print) -> None:
    """Add the houses of the unsplit layer where the split one, whose leaves are known, has nothing."""
    square = lambda leaves: np.array([[leaf[1] * np.cos(np.radians(leaf[2])), leaf[2]] for leaf in leaves], float).reshape(-1, 2) * 111320.0
    away = cKDTree(square(known)).query(square(others))[0] if known and others else np.full(len(others), np.inf)
    others = [leaf for leaf, metres in zip(others, away) if metres > 60]
    if not others:
        return
    log(f"      {len(others):,} more blocks where houses are missing")
    shapes = {cell: shapely.STRtree([shapely.Polygon(h[3][0]) for h in houses]) for cell, houses in found.items()}
    for house in _fetch(url, others, log):
        cell, shape = _home(house), shapely.Polygon(house[3][0])
        if cell in found and shape.is_valid:
            near = shapes[cell].geometries[shapes[cell].query(shape, predicate="intersects")]
            if not len(near) or shapely.area(shapely.intersection(shapely.make_valid(near), shape)).sum() < 0.3 * shape.area:
                found[cell].append(house)


def download(bounds, log=print) -> None:
    """Fetch the cells inside the bounds that are not there yet."""
    missing = {cell for cell in _cells(bounds) if not _path(cell).exists()}
    if not missing:
        return
    session = _session()
    found: dict[tuple, list] = {cell: [] for cell in missing}
    margin = 0.002
    for layer in _layers(session):
        west, south, east, north = layer["extent"]
        mine = [c for c in missing if west < (c[1] + 1) * CELL and c[1] * CELL < east and south < (c[0] + 1) * CELL and c[0] * CELL < north]
        if not mine:
            continue
        wanted = set(mine)
        within = lambda url: [leaf for leaf in _tree(session, url) if any((int(np.floor((leaf[2] + dy) / CELL)), int(np.floor((leaf[1] + dx) / CELL))) in wanted for dy in (-margin, margin) for dx in (-margin, margin))]
        leaves = within(layer["url"])
        log(f"      {layer['county']}: {len(leaves):,} blocks of buildings")
        for house in _fetch(layer["url"], leaves, log):
            if (cell := _home(house)) in found:
                found[cell].append(house)
        if layer.get("rest"):
            complete(layer["rest"], leaves, within(layer["rest"]), found, log)
    FOLDER.mkdir(parents=True, exist_ok=True)
    for cell, houses in found.items():
        _write(cell, houses)


@lru_cache(64)
def _read(cell: tuple) -> dict:
    with np.load(_path(cell)) as data:
        return {k: data[k] for k in data.files}


def features(frame: LocalFrame, half: float) -> list[dict]:
    """The buildings around the centre of the frame in the form of map features."""
    result = []
    for cell in _cells(frame.bounds(half)):
        if not _path(cell).exists():
            continue
        data = _read(cell)
        if not len(data["rings"]):
            continue
        lat, lon = data["points"][:, 1] * 1e-7 + cell[0] * CELL, data["points"][:, 0] * 1e-7 + cell[1] * CELL
        x, y = frame.to_local(lat, lon)
        points = np.round(np.column_stack([x, y]), 2)
        ring_at = np.concatenate([[0], np.cumsum(data["lengths"])])
        house_at = np.concatenate([[0], np.cumsum(data["rings"])])
        first = points[ring_at[house_at[:-1]]]
        for i in np.nonzero(np.abs(first).max(1) < half)[0]:
            rings = [points[ring_at[k]:ring_at[k + 1]].tolist() for k in range(house_at[i], house_at[i + 1])]
            rings = [[*ring, ring[0]] for ring in rings]
            kind = str(data["kind"][i])
            tags = {"building": "yes", "height": round(float(data["top"][i] - data["foot"][i]), 2), "survey": kind or "R"}
            result.append({"kind": "building", "type": "yes", "shape": "area", "tags": tags, "points": rings[0], "spot": spot(float(lat[ring_at[house_at[i]]]), float(lon[ring_at[house_at[i]]])), **({"holes": rings[1:]} if len(rings) > 1 else {})})
    return result


def covers(lat: float, lon: float) -> bool:
    return 21.8 < lat < 26.4 and 118.1 < lon < 122.1
