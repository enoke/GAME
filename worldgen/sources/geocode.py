from __future__ import annotations

import re
from dataclasses import dataclass

from .. import cache
from .http import request_json

NOMINATIM = "https://nominatim.openstreetmap.org/search"
REVERSE = "https://nominatim.openstreetmap.org/reverse"


@dataclass(frozen=True)
class Place:
    name: str
    lat: float
    lon: float
    label: str
    kind: str = ""
    aliases: tuple[str, ...] = ()  # other names, for searching photographs


def parse_position(text: str) -> tuple[float, float] | None:
    """Read 'latitude, longitude'. Returns None when the text is a place name."""
    match = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*[,\s]\s*([-+]?\d+(?:\.\d+)?)\s*", text)
    if not match:
        return None
    lat, lon = float(match[1]), float(match[2])
    if abs(lat) > 90 or abs(lon) > 180:
        raise ValueError(f"not a valid position: {text}")
    return lat, lon


def region(lat: float, lon: float) -> tuple[str, ...]:
    """Names of the district and province around a position, for searching photographs."""
    params = {"lat": f"{lat:.4f}", "lon": f"{lon:.4f}", "format": "jsonv2", "zoom": 10, "accept-language": "en"}
    try:
        reply = cache.document("region", params, lambda: request_json("GET", REVERSE, params=params))
    except Exception:
        return ()  # only makes the photo search less precise
    address = reply.get("address", {})
    names = [address.get(k) for k in ("national_park", "municipality", "county", "state_district", "state")]
    return tuple(dict.fromkeys(n for n in names if n))[:2]


PLACES = {"natural", "historic", "tourism", "man_made", "building", "place", "boundary", "leisure", "waterway", "landuse", "mountain_pass"}
WIKIDATA = "https://www.wikidata.org/w/api.php"


def _wikidata(text: str) -> Place | None:
    """Famous places by their name in any language. OpenStreetMap often lacks the Chinese one."""
    for language in ("zh", "en"):
        params = {"action": "wbsearchentities", "search": text, "language": language, "uselang": "zh-tw", "format": "json", "limit": 5}
        found = cache.document("wikisearch", params, lambda: request_json("GET", WIKIDATA, params=params)).get("search", [])
        if not found:
            continue
        ids = [entry["id"] for entry in found]
        params = {"action": "wbgetentities", "ids": "|".join(ids), "props": "claims|labels", "languages": "zh-tw|zh|en", "format": "json"}
        entities = cache.document("wikientity", params, lambda: request_json("GET", WIKIDATA, params=params)).get("entities", {})
        for key in ids:
            claims = entities.get(key, {}).get("claims", {}).get("P625")
            value = claims and claims[0].get("mainsnak", {}).get("datavalue", {}).get("value")
            if value and value.get("globe", "").endswith("Q2"):  # on Earth
                labels = {k: v["value"] for k, v in entities[key].get("labels", {}).items()}
                name = labels.get("zh-tw") or labels.get("zh") or labels.get("en") or text
                return Place(text, float(value["latitude"]), float(value["longitude"]), name, f"wikidata/{key}", tuple(dict.fromkeys(n for n in (labels.get("en"), name, text) if n)))
    return None


def named(name: str, position: str) -> Place:
    """A scene with a chosen name and centre, for a spot between several places."""
    spot = parse_position(position)
    if not spot:
        raise ValueError(f"not a valid position: {position}")
    return Place(name.strip(), *spot, label=name.strip(), kind="position", aliases=region(*spot))


def find(text: str) -> Place:
    position = parse_position(text)
    if position:
        return Place(text.strip(), *position, label=text.strip(), kind="position", aliases=region(*position))
    text = text.strip()
    params = {"q": text, "format": "jsonv2", "limit": 8, "namedetails": 1, "accept-language": "zh-TW,en"}
    hits = cache.document("geocode", params, lambda: request_json("GET", NOMINATIM, params=params))
    # A street or a stop may carry the name of the thing itself.
    hits = [h for h in hits if h.get("category") in PLACES] or hits
    if not hits or float(hits[0].get("importance") or 0) < 0.2:
        try:
            known = _wikidata(text)
        except Exception:
            known = None
        if known:
            return known
    if not hits:
        raise LookupError(f"no place found for: {text}")
    hit = hits[0]
    names = hit.get("namedetails") or {}
    aliases = [names.get("name:en"), names.get("name"), text]
    return Place(text, float(hit["lat"]), float(hit["lon"]), hit["display_name"], f"{hit.get('category')}/{hit.get('type')}",
                 tuple(dict.fromkeys(n for n in aliases if n)))
