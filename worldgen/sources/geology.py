"""What kind of rock lies below a place, from the geological maps that Macrostrat has collected."""

from __future__ import annotations

import re

from ..geo import LocalFrame
from .http import request_json

API = "https://macrostrat.org/api/v2/geologic_units/map"
CREDIT = {"source": "Macrostrat geologic maps", "license": "CC BY 4.0", "credit": "Macrostrat and the geological surveys", "url": "https://macrostrat.org/"}
LOOSE = re.compile(r"alluvi|quaternary|holocene|unconsolidated|glacial|moraine|^\s*sediments?\s*\|\s*sedimentary\s*$|water|ice\b")
MASSIVE = re.compile(r"volcan|igneous|plutonic|granit|basalt|andesit|rhyolit|gabbro|diorit|lava|pyroclastic|gneiss")
# Metres from one bed to the next, the thinnest first.
BEDS = ((re.compile(r"slate|shale|schist|phyllit|argillit|mudstone"), 0.14), (re.compile(r"sandstone|limestone|dolom|conglomerat|chalk|carbonate"), 0.50), (re.compile(r"sediment"), 0.18))


def thickness(units: list[dict]) -> float:
    """How thick the beds are in which the rock splits, 0 for rock without beds. The finest map comes first; soil on top of the rock does not count."""
    for unit in units:
        text = f"{unit.get('name') or ''} | {unit.get('lith') or ''}".lower()
        if LOOSE.search(text):
            continue
        if MASSIVE.search(text):
            return 0.0
        for words, metres in BEDS:
            if words.search(text):
                return metres
    return 0.0


def fetch(frame: LocalFrame) -> dict:
    found = request_json("GET", API, params={"lat": round(frame.lat, 4), "lng": round(frame.lon, 4)})
    units = found.get("success", {}).get("data", [])
    return {"beds": thickness(units), "name": units[0].get("name", "") if units else ""}
