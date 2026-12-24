"""Freely licensed photographs of a place, from Wikimedia Commons and Openverse."""

from __future__ import annotations

import html
import re
import time
from pathlib import Path

import requests

from .. import cache
from ..config import USER_AGENT
from ..geo import LocalFrame
from .http import request_json

API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE = "https://api.openverse.org/v1/images/"
FREE = re.compile(r"^(cc0|cc[ -]by(-sa)?[ -]\d|public domain|pd\b)", re.I)
UNWANTED = re.compile(r"\b(map|logo|diagram|panoramio-map|portrait|interior|museum|sign|plaque|stamp|flag|coat of arms|church|car|bus|bird)\b", re.I)


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", value or ""))).strip()


def _month(value: str) -> int | None:
    match = re.search(r"\b(?:19|20)\d\d[-:](\d\d)", value or "")
    return int(match[1]) if match and 1 <= int(match[1]) <= 12 else None


ENOUGH = 40


def _describe(titles: dict[str, dict]) -> list[dict]:
    """Look up licence, author and address of Commons files, and drop what cannot be used."""
    photos, order = [], list(titles)
    for start in range(0, len(order), 50):
        block = order[start:start + 50]
        params = {"action": "query", "format": "json", "titles": "|".join(block), "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
                  "iiurlwidth": 960, "iiextmetadatafilter": "LicenseShortName|LicenseUrl|Artist|DateTimeOriginal|ImageDescription"}
        reply = cache.document("photoinfo", params, lambda: request_json("POST", API, data=params))
        for page in reply.get("query", {}).get("pages", {}).values():
            info = (page.get("imageinfo") or [{}])[0]
            meta = {k: v.get("value", "") for k, v in info.get("extmetadata", {}).items()}
            licence = _text(meta.get("LicenseShortName", ""))
            if info.get("mime") != "image/jpeg" or info.get("width", 0) < 1000 or not FREE.match(licence) or not info.get("thumburl"):
                continue
            if UNWANTED.search(page["title"]):
                continue
            photos.append({**titles.get(page["title"], {"title": page["title"], "distance": None}), "url": info["thumburl"], "page": info["descriptionurl"],
                           "width": info["width"], "height": info["height"], "license": licence, "license_url": meta.get("LicenseUrl", ""),
                           "author": _text(meta.get("Artist", "")) or "unknown", "month": _month(meta.get("DateTimeOriginal", "")), "source": "Wikimedia Commons"})
    return photos


def nearby(frame: LocalFrame, wanted: int) -> list[dict]:
    """Photos taken here, nearest first. The circle grows until it holds enough of them."""
    found: dict[str, dict] = {}
    for radius in (800, 2500, 10000):
        params = {"action": "query", "format": "json", "list": "geosearch", "gscoord": f"{frame.lat:.6f}|{frame.lon:.6f}",
                  "gsradius": radius, "gsnamespace": 6, "gslimit": 400}
        reply = cache.document("nearby", params, lambda: _answer(request_json("GET", API, params=params)))
        for hit in reply.get("query", {}).get("geosearch", []):
            found.setdefault(hit["title"], {"title": hit["title"], "distance": hit["dist"]})
        if len(found) >= wanted:
            break
    order = sorted(found.values(), key=lambda p: p["distance"])[:wanted]
    return sorted(_describe({p["title"]: p for p in order}), key=lambda p: p["distance"])


def _answer(reply: dict) -> dict:
    """Commons reports a busy search inside a normal answer. That must not be cached as 'no photos'."""
    if "error" in reply:
        raise OSError(reply["error"].get("info", "photo search failed"))
    return reply


def named(name: str) -> list[dict]:
    """Commons photos whose title or description names the place."""
    params = {"action": "query", "format": "json", "list": "search", "srnamespace": 6, "srlimit": 100, "srsearch": f'filetype:bitmap "{name}"'}
    reply = cache.document("named", params, lambda: _answer(request_json("GET", API, params=params)))
    return _describe({hit["title"]: {"title": hit["title"], "distance": None} for hit in reply.get("query", {}).get("search", [])})


def openverse(name: str) -> list[dict]:
    """Freely licensed photos from many collections. Without an account only a few searches a day are allowed."""
    params = {"q": name, "license": "cc0,by,by-sa,pdm", "category": "photograph", "page_size": 20}
    reply = cache.document("openverse", params, lambda: request_json("GET", OPENVERSE, params=params, attempts=1))
    return [{"title": hit.get("title") or hit["id"], "distance": None, "url": hit["thumbnail"], "page": hit["foreign_landing_url"], "width": hit.get("width") or 0,
             "height": hit.get("height") or 0, "license": f"CC {hit['license'].upper()} {hit.get('license_version') or ''}".strip(), "license_url": hit.get("license_url", ""),
             "author": hit.get("creator") or "unknown", "month": None, "source": f"Openverse ({hit.get('source')})"}
            for hit in reply.get("results", []) if not UNWANTED.search(hit.get("title") or "")]


def search(frame: LocalFrame, names: tuple[str, ...] = (), wanted: int = 220, log=print) -> list[dict]:
    """Photos by position. Where few exist, photos that name the place, from Commons and then from Openverse."""
    steps = [lambda: nearby(frame, wanted)]
    steps += [lambda n=n: named(n) for n in names[:2]] + [lambda n=n: openverse(n) for n in names[:1]]
    photos: dict[str, dict] = {}
    for step in steps:
        if len(photos) >= ENOUGH:
            break
        for pause in (6, 20, 0):  # a busy search often answers a little later
            try:
                for photo in step():
                    photos.setdefault(photo["page"], photo)
                break
            except Exception as error:
                if not pause or "busy" not in str(error):
                    log(f"      a photo search failed: {error}")
                    break
                time.sleep(pause)
    return list(photos.values())


def download(photo: dict, session=requests.Session()) -> Path | None:
    path = cache.path_for("photo", photo["title"], ".jpg")
    if path.exists():
        path.touch()
        return path
    for attempt in range(3):
        try:
            reply = session.get(photo["url"], headers={"User-Agent": USER_AGENT}, timeout=20)
        except requests.RequestException:
            continue
        if reply.status_code == 429:
            time.sleep(min(float(reply.headers.get("Retry-After", 3)), 10))
            continue
        if not reply.ok or not reply.content.startswith(b"\xff\xd8"):
            return None
        path.write_bytes(reply.content)
        return path
    return None
