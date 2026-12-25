"""Rivers, paths, cliffs and buildings from OpenStreetMap, in local metres."""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np

from .. import cache
from ..geo import LocalFrame
from . import osm_extract
from .http import request_json

SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter", "https://overpass.openstreetmap.fr/api/interpreter"]
KEYS = ("waterway", "natural", "highway", "building", "landuse", "leisure", "amenity", "tourism", "building:part", "man_made", "historic", "barrier", "railway", "power")
TAGS = KEYS + ("lanes", "oneway", "highspeed", "sidewalk", "ref", "name", "ruins", "historic", "religion", "surface", "width", "height", "building:levels", "intermittent", "water", "wetland", "bridge", "tunnel", "layer", "location", "building:part", "building:material", "building:colour", "building:facade:colour", "building:facade:material",
               "building:min_level", "min_height", "roof:shape", "roof:height", "roof:levels", "roof:colour", "roof:material", "wikidata", "name:en", "species", "genus", "species:zh", "taxon", "leaf_type", "sport", "area")
# Large areas are relations. Woods are left out: theirs can cover a whole mountain range.
RELATIONS = "water|sand|beach|shingle|scree|bare_rock|glacier|wetland"
CREDIT = {"source": "OpenStreetMap", "license": "ODbL 1.0", "credit": "© OpenStreetMap contributors", "url": "https://www.openstreetmap.org/copyright"}


def query(bounds) -> str:
    # Whole hundredths of a degree, so places close together share one download.
    west, south, east, north = (f(v * 100) / 100 for f, v in zip((math.floor, math.floor, math.ceil, math.ceil), bounds))
    box = f"({south:.2f},{west:.2f},{north:.2f},{east:.2f})"
    parts = "".join(f'nwr["{key}"]{box};' for key in (*KEYS[:6], "building:part")) + f'node["amenity"="parking"]{box};way["amenity"="parking"]{box};node["tourism"="viewpoint"]{box};'
    return f'[out:json][timeout:50];({parts});out tags geom;rel["natural"~"^({RELATIONS})$"]{box};out geom;rel["building"]{box};out geom;'


def _join(pieces: list[list[dict]]) -> list[list[dict]]:
    """Connect open pieces of a border into rings. Pieces come in any order and direction."""
    key = lambda node: (round(node["lat"], 7), round(node["lon"], 7))
    pieces, rings = [list(p) for p in pieces if len(p) > 1], []
    while pieces:
        ring = pieces.pop()
        while key(ring[0]) != key(ring[-1]):
            for i, piece in enumerate(pieces):
                if key(piece[0]) == key(ring[-1]):
                    ring += piece[1:]
                elif key(piece[-1]) == key(ring[-1]):
                    ring += piece[-2::-1]
                else:
                    continue
                pieces.pop(i)
                break
            else:
                break
        rings.append(ring)
    return rings


def _rings(element: dict):
    if element["type"] == "node":
        yield "point", [element]
    elif element["type"] == "way":
        yield "line", element.get("geometry", [])
    else:
        yield from (("line", ring) for ring in _member_rings(element, ("outer", "")))


def _member_rings(element: dict, roles: tuple) -> list[list[dict]]:
    return _join([m["geometry"] for m in element.get("members", []) if m.get("role") in roles and m.get("geometry") and all(m["geometry"])])


def _local(frame: LocalFrame, nodes: list[dict]) -> list[list[float]]:
    nodes = [node for node in nodes if node]  # a point outside the requested box may be missing
    if not nodes:
        return []
    x, y = frame.to_local([node["lat"] for node in nodes], [node["lon"] for node in nodes])
    return np.round(np.column_stack([x, y]), 2).tolist()


def fetch(frame: LocalFrame, half: float) -> list[dict]:
    bounds = frame.bounds(half)
    if osm_extract.covers(bounds):
        return read(frame, osm_extract.elements(bounds))
    text = query(bounds)

    def download():
        """Ask every server at once and take the first good answer."""
        pool, failure = ThreadPoolExecutor(len(SERVERS)), None
        try:
            jobs = [pool.submit(request_json, "POST", server, data={"data": text}, attempts=3, timeout=40) for server in SERVERS]
            for job in as_completed(jobs):
                try:
                    reply = job.result()
                except Exception as error:
                    failure = error
                    continue
                if "remark" not in reply:  # a remark means the server gave up part way
                    return reply["elements"]
            raise failure or RuntimeError("OpenStreetMap servers gave no complete answer")
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    return read(frame, cache.document("osm", text, download))


def spot(lat: float, lon: float) -> list[float]:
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
    features = []
    for element in elements:
        tags = {k: v for k, v in element.get("tags", {}).items() if k in TAGS}
        kind = next((k for k in KEYS if k in tags), None)
        if not kind:
            continue
        holes = [_local(frame, ring) for ring in _member_rings(element, ("inner",))] if element["type"] == "relation" else []
        for shape, nodes in _rings(element):
            points = _local(frame, nodes)
            if not points:
                continue
            closed = shape == "line" and len(points) > 3 and points[0] == points[-1]
            if closed and kind == "highway" and element["type"] == "way" and tags[kind] not in ("pedestrian", "platform") and tags.get("area") != "yes":
                closed = False  # a path once around a block of houses, not a square as large as the block
            features.append({"kind": kind, "type": tags[kind], "shape": "area" if closed else shape, "tags": tags, "points": points, "spot": spot(**{k: next(node for node in nodes if node)[k] for k in ("lat", "lon")}), **({"holes": holes} if holes else {})})
    return features
