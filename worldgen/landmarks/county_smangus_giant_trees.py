"""The giant trees of Smangus: cypresses of two thousand years and more, at the end of a five kilometre walk from the village.

Places, girths and heights are those of the map, which has them from the numbered boards along the loop trail.
The largest one follows photos. The limbs of the others are drawn by lot, because no survey of them is public.
"""

from __future__ import annotations

from ..mesh import Mesh
from . import _county_mountains as M

NAME = "司馬庫斯神木群"
POSITION = (24.576100, 121.367980)
VIEW = ((24.576390, 121.367880), (24.576474, 121.367891))
REACH = 150.0
SWITCH = 260.0
SOURCES = [
    M.MAP, M.DTM,
    {"source": "照片（只用於比對大老爺神木的樹形）", "license": "facts only", "credit": "Missing Piece（Mavis & Mercy）", "url": "https://medium.com/missing-piece/unlocked-taiwan-trip-to-qalang-smangus-ii-chinsbu-34ef311a5709"},
]
# Limbs of the largest tree as seen from the trail: height, degrees clockwise from the viewer, length, thickness against the trunk
OLD_MAN = {"limbs": [(5.4, 85, 4.4, 0.32), (7.6, 100, 1.3, 0.22), (7.9, -88, 2.9, 0.50), (12.0, 160, 2.6, 0.40), (15.0, 40, 2.4, 0.34), (18.0, -30, 2.2, 0.36)]}
TREES = [  # name on the map, latitude, longitude, girth, height
    ("大老爺神木", 24.576474, 121.367891, 19.1, 45, OLD_MAN),
    ("8號巨木", 24.575082, 121.367426, 13.0, 40, {}), ("10號巨木", 24.575488, 121.367744, 10.7, 35, {}), ("11號巨木", 24.575590, 121.367760, 8.0, 35, {}),
    ("12號巨木", 24.575636, 121.367973, 8.9, 32, {}), ("13號巨木", 24.575805, 121.367871, 9.7, 33, {}), ("14號巨木", 24.575927, 121.368083, 9.2, 33, {}),
    ("16號巨木", 24.575976, 121.367969, 7.8, 22, {}), ("17號巨木", 24.576012, 121.368264, 7.6, 25, {}), ("18號巨木", 24.576202, 121.368384, 7.4, 28, {}),
    ("19號巨木", 24.576260, 121.368378, 12.2, 35, {}), ("20號巨木", 24.576491, 121.368376, 7.2, 32, {}), ("21號巨木", 24.576569, 121.368317, 13.9, 37, {}),
    ("22號巨木", 24.576507, 121.368042, 7.8, 32, {}), ("25號巨木", 24.576583, 121.367740, 7.1, 35, {}), ("27號巨木", 24.576273, 121.368084, 9.2, 31, {}),
    ("28號巨木", 24.576170, 121.368066, 6.8, 28, {}), ("30號巨木", 24.576292, 121.367860, 8.3, 28, {}),
    ("31號巨木", 24.576156, 121.367873, 6.1, 36, {}),  # the map says 60 m, which no neighbour comes near
]
# Smaller trees that stand within a few metres of a larger one. Their mapped places overlap, so only the larger is drawn.
SMALL = ("24號巨木", "26號巨木", "29號巨木")


def amend(features) -> None:
    M.quiet(features, {t[0] for t in TREES} | set(SMALL))
    M.glade(features, "county_smangus_giant_trees", TREES)


def replaces(feature: dict) -> bool:
    """The boardwalk of the loop, which would otherwise be drawn as a concrete bridge."""
    return feature["kind"] == "highway" and feature["tags"].get("bridge") == "boardwalk" and feature["tags"].get("name", "").startswith("司馬庫斯神木群")


def build(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 2300)
    for f in features:
        if replaces(f):
            M.boardwalk(mesh, ground, f["points"])
    return mesh


def build_far(frame, ground, features) -> Mesh:
    mesh = Mesh()
    M.grove(mesh, frame, ground, features, TREES, 2300, fence=False, detail=0.12)
    return mesh
