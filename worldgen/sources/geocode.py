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


def find(text: str) -> Place:
    position = parse_position(text)
    if position:
        return Place(text.strip(), *position, label=text.strip(), kind="position", aliases=region(*position))
    params = {"q": text, "format": "jsonv2", "limit": 1, "namedetails": 1, "accept-language": "zh-TW,en"}
    hits = cache.document("geocode", params, lambda: request_json("GET", NOMINATIM, params=params))
    if not hits:
        raise LookupError(f"no place found for: {text}")
    hit = hits[0]
    names = hit.get("namedetails") or {}
    aliases = [names.get("name:en"), names.get("name"), text.strip()]
    return Place(text.strip(), float(hit["lat"]), float(hit["lon"]), hit["display_name"], f"{hit.get('category')}/{hit.get('type')}",
                 tuple(dict.fromkeys(n for n in aliases if n)))
