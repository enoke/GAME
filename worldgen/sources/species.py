"""Plants recorded nearby, from GBIF. The counts show what observers noticed, not how much grows."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from .. import cache
from ..geo import LocalFrame
from .http import request_json

API = "https://api.gbif.org/v1"
PLANTS = 6
CREDIT = {"source": "GBIF occurrence search", "license": "CC0 / CC BY / CC BY-NC per record", "credit": "GBIF.org and its data publishers", "url": "https://www.gbif.org/"}


def group(info: dict) -> str:
    if info.get("phylum") in ("Bryophyta", "Marchantiophyta"):
        return "moss"
    if info.get("class") == "Polypodiopsida":
        return "fern"
    if info.get("class") == "Pinopsida":
        return "conifer"
    if info.get("family") in ("Poaceae", "Cyperaceae", "Juncaceae"):
        return "grass"
    if info.get("family") in ("Betulaceae", "Fagaceae", "Salicaceae", "Sapindaceae", "Lauraceae", "Ulmaceae", "Malvaceae", "Myrtaceae"):
        return "tree_or_shrub"
    if info.get("family") == "Ericaceae":
        return "heath"
    return "herb"


def fetch(frame: LocalFrame, limit: int = 40) -> dict:
    for half in (5000, 15000, 50000):
        west, south, east, north = frame.bounds(half)
        params = {"taxonKey": PLANTS, "hasCoordinate": "true", "decimalLatitude": f"{south:.4f},{north:.4f}",
                  "decimalLongitude": f"{west:.4f},{east:.4f}", "limit": 0, "facet": "speciesKey", "facetLimit": limit}
        reply = cache.document("gbif", params, lambda: request_json("GET", f"{API}/occurrence/search", params=params))
        if reply["count"] >= 200:
            break
    counts = reply["facets"][0]["counts"] if reply.get("facets") else []

    def describe(entry: dict) -> dict:
        key = entry["name"]
        info = cache.document("taxon", key, lambda: request_json("GET", f"{API}/species/{key}"))
        return {"name": info.get("canonicalName", key), "family": info.get("family", ""), "group": group(info), "records": entry["count"]}

    with ThreadPoolExecutor(6) as pool:
        plants = list(pool.map(describe, counts))
    return {"radius_km": half / 1000, "records": reply["count"], "plants": plants}
