"""Models of famous structures that map data alone cannot describe.

Each module in this package describes one landmark and offers:

    NAME = "東京鐵塔"
    POSITION = (35.65858, 139.74543)            latitude, longitude
    SOURCES = [{"source", "license", "credit", "url"}, ...]     what the measurements come from
    def replaces(feature: dict) -> bool         map features the model stands in for
    def build(frame, ground, features) -> Mesh  the model in local metres of the scene

Optional:

    def site(frame, ground, features) -> list[dict]    ground to level first, see terrain.level_sites
    def build_far(frame, ground, features) -> Mesh     a simple version for more than SWITCH metres away
    REACH = 900.0                                      metres from POSITION to its farthest part, for whole regions
    VIEW = ((lat, lon), (lat, lon))                    where to stand at the start, and what to look at
    NEEDS = ("indoors",)                               other folders of worldgen that the model is made with
    FLOODLIGHT = 0.5                                   how strongly lamps light it up after dark, 0 to 1
    def amend(features) -> None                        add missing tags to map features, or whole features, before
                                                       anything is built: building:levels, height, building:colour,
                                                       roof:shape, roof:colour, building:material, surface, width
    def trees(frame, features) -> list[dict]           single trees that matter to the look of the place:
                                                       {"species": key, "x": m, "y": m, "height": m}, see TREES;
                                                       a piece of a hedge, one metre long, also has "turn", its direction in radians from east to north

ground(x, y) gives the height of the terrain in metres. The model is used in every
scene whose walkable terrain contains POSITION. A place with many buildings, such as
a campus, is one landmark: a package whose build() returns all of its models in one mesh.
Raised letters for gates and signs come from worldgen.lettering.write.
"""

from __future__ import annotations

import importlib
import pkgutil
import warnings

from ..geo import LocalFrame


TREES = {"broadleaf": "闊葉樹（台灣欒樹等）", "alstonia": "黑板樹", "terminalia": "小葉欖仁", "date_palm": "布迪椰子、海棗", "araucaria": "南洋杉", "camphor": "樟樹", "laurel": "楠木、青剛櫟", "acacia": "相思樹", "juniper": "龍柏", "hedge": "修剪過的綠籬", "betel": "檳榔", "banyan": "榕樹", "sweetgum": "楓香", "royal_palm": "大王椰子", "bald_cypress": "落羽松", "pine": "松樹", "cedar": "柳杉、檜木",
         "cherry": "櫻花、梅花", "flame": "鳳凰木", "bamboo": "竹叢", "shrub": "灌木與綠籬", "bush": "高灌木", "clipped": "修剪成雲片的羅漢松", "poplar": "高瘦的淺色樹幹（白千層等）"}


def everything() -> list:
    """All landmark modules. One that cannot be loaded is left out with a warning."""
    found = []
    for entry in pkgutil.iter_modules(__path__):
        if entry.name.startswith("_"):  # shared parts, not a landmark
            continue
        try:
            found.append(importlib.import_module(f"{__name__}.{entry.name}"))
        except Exception as error:
            warnings.warn(f"landmark {entry.name} left out: {type(error).__name__}: {error}")
    return found


def inside(frame: LocalFrame, half: float) -> list:
    """Landmark modules whose position lies in the walkable square."""
    return [module for module in everything() if max(abs(v) for v in frame.to_local(*module.POSITION)) < half - 100]


def settle(famous: list, frame: LocalFrame, ground, features: list[dict]) -> None:
    """Let every landmark find its place in this frame. replaces() is not told the frame, so some rely on what site() saw last."""
    for module in famous:
        claim = getattr(module, "claim", None)
        if hasattr(claim, "shape"):
            claim.shape = None  # a claim from another frame would take away the wrong houses
        if hasattr(module, "site"):
            try:
                module.site(frame, ground, features)
            except Exception:
                pass  # a place that lies mostly outside
