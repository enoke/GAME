"""Xiuluan: the old hanging bridge over the Tapunao stream with its concrete portals, the bridge at the warship rock, and that rock itself.

The bridges lie where the map and the aerial picture have them. Heights are estimates from photos.
"""

from __future__ import annotations

import numpy as np

from ..mesh import Mesh
from . import _county_mountains as M
from . import _hsinchu_parts as H

NAME = "秀巒控溪吊橋與軍艦岩"
POSITION = (24.621000, 121.286900)
VIEW = ((24.620160, 121.286860), (24.620264, 121.287716))
REACH = 140.0
SOURCES = [
    M.MAP, M.DTM, M.ORTHO,
    {"source": "控溪吊橋：斑駁水泥塔柱與綠色欄杆（照片只用於比對）", "license": "facts only", "credit": "yam 輕旅行（Jamie 慢森活）", "url": "https://travel.yam.com/article/121781"},
    {"source": "秀巒軍艦岩：岩壁外觀照片（只用於比對）", "license": "facts only", "credit": "微笑台灣", "url": "https://smiletaiwan.cw.com.tw/article/1604"},
]
OLD = ("秀巒吊橋", (24.620190, 121.286940), (24.620264, 121.287716))
SHIP = ("軍艦岩吊橋", (24.621299, 121.286584), (24.621669, 121.286823))
# The map draws the river 20 m west of its true bed, through the place of the rock, which therefore stands that much further west: middle, half width, half length, compass direction of the length, height above the river
BLOCK = (-79.5, 98.0, 5.5, 6.8, 340.0, 14.0)
RIDGE = (-73.5, 79.0, 5.0, 15.0, 325.0, 8.5)
OPEN = [[(-92, 66), (-66, 60), (-56, 84), (-62, 114), (-84, 118), (-94, 98)]]
ANCHORS = {"控溪吊橋": (32.3, -85.2)}
PALE = tuple(H.tone(c) for c in ("#8d8a83", "#7e7b75", "#6f6c67", "#9a968d", "#85807a"))


def amend(features) -> None:
    M.clear(features, "county_xiuluan", ANCHORS, OPEN, ground=("natural", "scree"))


def site(frame, ground, features) -> list[dict]:
    return []


def replaces(feature: dict) -> bool:
    return feature["kind"] == "highway" and bool(feature["tags"].get("bridge")) and feature["tags"].get("name") in (OLD[0], SHIP[0])


def _rock(mesh: Mesh, ground, ox: float, oy: float, body, seed: int, river: float) -> None:
    """A block with upright walls and level beds, like the hull of a ship."""
    x, y, wide, long, heading, height = body
    n = 48
    theta = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.c_[np.sin(theta), np.cos(theta)]
    along = np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))])
    u, v = d @ along, d @ np.array([along[1], -along[0]])
    plan = (np.abs(u / long) ** 4 + np.abs(v / wide) ** 4) ** -0.25
    share = np.r_[0, np.linspace(0.06, 1, 18)][:, None]
    foot = min(river, float(np.min(ground(ox + x + plan * d[:, 0], oy + y + plan * d[:, 1]))))
    M.tower(mesh, ox + x, oy + y, theta, plan * (1.08 - 0.12 * share), foot - 2 + share * (river + height + 1.2 * u - foot + 2), seed, column=3.6, bed=2.4, strength=0.8, ochre=0.1, green=0.35, colours=PALE)


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    ox, oy = frame.to_local(*POSITION)
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    river = float(np.min(ground(ox + BLOCK[0] + 22 * np.cos(a), oy + BLOCK[1] + 22 * np.sin(a))))
    _rock(mesh, ground, ox, oy, RIDGE, 23, river)
    _rock(mesh, ground, ox, oy, BLOCK, 29, river)
    random = np.random.default_rng(8)
    M.boulders(mesh, ground, np.c_[random.uniform(-44, -22, 40), random.uniform(44, 92, 40)] + [ox, oy], random.uniform(0.6, 3.2, 40), 9, PALE)
    green, orange, worn = H.tone("#3f7a5c", 0.5), H.tone("#b0603a", 0.55), H.tone("#b9b2a6")
    M.hanging_bridge(mesh, ground, *M.crossing(frame, features, *OLD), 1.8, 0.012, 7.5, "concrete", None, metal=worn, rail=green, hand=green)
    M.hanging_bridge(mesh, ground, *M.crossing(frame, features, *SHIP), 1.6, 0.008, 6.0, "steel", None, "軍艦岩吊橋", metal=orange, rail=orange, hand=orange, deck=H.tone("#9a6a4c"))
    return mesh
