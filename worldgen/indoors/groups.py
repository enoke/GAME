"""What stands in the middle of a room where its walls and rows leave it bare.

A group is a handful of pieces that belong together: two sofas and a table, shelves back to back, a table that a team
has pushed together. It goes only where a way stays free on all of its sides, so nobody is ever locked in by one.
"""

from __future__ import annotations

from functools import cache

import numpy as np
from scipy.ndimage import distance_transform_cdt
from shapely import contains_xy

from .pieces import PIECES

STEP = 0.15  # of the grid in which bare floor is looked for
WAY = 0.95  # around a group; plan.connect asks for 0.8
OAK = (0.50, 0.37, 0.23)
PAINTS = [(0.45, 0.10, 0.06), (0.06, 0.20, 0.38), (0.48, 0.35, 0.08), (0.10, 0.28, 0.18), (0.30, 0.14, 0.32), (0.10, 0.10, 0.11)]
CLOTH = [(0.16, 0.18, 0.21), (0.28, 0.22, 0.16), (0.09, 0.15, 0.20), (0.25, 0.08, 0.07), (0.11, 0.17, 0.12), (0.36, 0.32, 0.26)]
# What wants to be seen or used from the front: how far the floor before it stays free, and how wide.
SEEN = {"whiteboard": 2.4, "blackboard": 2.4, "written_board": 2.4, "chalked_board": 2.4, "chalk_plot": 2.4, "canvas": 2.4, "lit_canvas": 2.4, "television": 1.8, "home_screen": 1.8, "home_screen_on": 1.8,
        "small_board": 1.1, "great_picture": 1.4, "monitor_wall": 1.5, "show_wall": 1.2, "show_wall_b": 1.2, "film_wall": 2.2, "food_counter": 1.6, "coffee_bar": 1.4, "counter": 1.1, "info_desk": 1.3, "cashier": 1.2}


def _around(kind: str, away: float, turns, colour="seat", start: float = 0.0) -> list[tuple]:
    """Seats in a ring that look at its middle."""
    return [(kind, away * np.sin(np.radians(a + start)), away * np.cos(np.radians(a + start)), a + start + 180, colour, True) for a in turns]


def _backs(kind: str, count: int, colour=None) -> list[tuple]:
    """Two rows back to back."""
    w, d = PIECES[kind].size[:2]
    return [(kind, (k - (count - 1) / 2) * (w + 0.01), s * (d / 2 + 0.005), 0 if s > 0 else 180, colour, False) for k in range(count) for s in (1, -1)]


def _tables(count: int, colour="top") -> list[tuple]:
    """Tables pushed together, and who sits at them."""
    parts = []
    for k in range(count):
        x = (k - (count - 1) / 2) * 1.41
        for s in (1, -1):
            parts.append(("table", x, s * 0.36, 0 if s > 0 else 180, colour, False))
            parts += [("chair", x + t, s * 0.98, 180 if s > 0 else 0, "seat", True) for t in (-0.35, 0.35)]
    return parts


def _screens(count: int) -> list[tuple]:
    parts = []
    for k in range(count):
        x = (k - (count - 1) / 2) * 1.41
        for s in (1, -1):
            look = 180 if s > 0 else 0
            parts += [("table", x, s * 0.36, look, (0.62, 0.62, 0.61), False), ("computer", x, s * 0.27, look, None, True, 0.745), ("office_chair", x, s * 0.98, look, "cloth", True)]
    return parts


@cache
def groups() -> dict[str, list[tuple]]:
    """(piece, right, ahead, look, colour, loose, height); a colour in quotes is one of the house, "paint" and "cover" any."""
    return {
        "talk": [("round_table", 0, 0, 0, "top", False), *_around("chair", 0.84, (0, 90, 180, 270), start=20)],
        "three": [("round_table", 0, 0, 0, OAK, False), *_around("chair", 0.84, (0, 120, 240), start=35)],
        "pair": [("low_table", 0, 0, 0, None, False), ("armchair", -0.98, 0, 90, "cover", False), ("armchair", 0.98, 0, 270, "cover", False)],
        "tea": [("low_table", 0, -0.45, 0, None, False), ("sofa", 0, 0.56, 180, "cover", False), ("armchair", -0.98, -0.45, 90, "cover", False), ("armchair", 0.98, -0.45, 270, "cover", False)],
        "sofas": [("low_table", 0, 0, 0, None, False), ("sofa", 0, 1.0, 180, "cover", False), ("sofa", 0, -1.0, 0, "cover", False), ("plant", 1.25, 1.1, 0, None, False)],
        "new_titles": [("book_table", 0, 0, 0, None, False), ("poster_stand", -1.35, 0, 0, None, False)],
        "seminar": [("rolling_board", 0, 0.72, 180, None, False), ("bench", 0, -0.66, 0, None, False)],
        "prototype": [("robot", -0.55, 0, 0, None, False), ("poster_stand", 0.83, 0, 0, None, False)],
        "team_cups": [("trophy_case", 0, 0.24, 0, None, False), ("bench", 0, -0.26, 180, None, False)],
        "returns": [("tray_cart", -0.54, 0, 0, None, False), ("bins", 0.36, -0.11, 0, None, False)],
        "intermission": [("planter", 0, 0, 0, None, False), ("bench", 0, 0.66, 0, None, False), ("bench", 0, -0.66, 180, None, False)],
        "ring": [("ring_sofa", 0, 0, 0, "cover", False)],
        "team": _tables(1),
        "teams": _tables(2),
        "plan": [*[(k, x, y - 0.45, look, c, loose) for k, x, y, look, c, loose in _tables(1)], ("rolling_board", 0, 1.35, 180, "paint", False)],
        "screens": _screens(1),
        "screen_row": _screens(2),
        "shelves": _backs("low_shelf", 2),
        "shelf_row": _backs("low_shelf", 4),
        "cases": _backs("bookcase", 2),
        "journals": _backs("magazines", 2),
        "cabinets": _backs("cabinet", 2),
        "stores": _backs("store_shelf", 2),
        "lockers": _backs("lockers", 4),
        "benches": [*_backs("bench", 1), ("plant", -1.05, 0, 0, None, False), ("plant", 1.05, 0, 0, None, False)],
        "garden": [("plant", 0, 0, 0, None, False), ("plant", 0.52, 0.24, 70, None, False), ("plant", -0.50, 0.32, 160, None, False), ("plant", 0.14, -0.55, 250, None, False), ("plant", -0.42, -0.36, 20, None, False)],
        "copier": [("copier", -0.72, 0, 0, None, False), ("table", 0.42, 0, 0, "top", False), ("carton", 0.3, 0.05, 0, None, True), ("papers", 0.75, 0.0, 10, None, True, 0.745)],
        "foosball": [("foosball", 0, 0, 0, None, False)],
        "ping_pong": [("ping_pong", 0, 0, 0, None, False)],
        "pod": [("pod", 0, 0, 0, "cover", False)],
        "spare": [("chair_stack", -0.62, 0.0, 0, "seat", False), ("chair_stack", 0.02, 0.0, 0, "seat", False), ("folded_tables", 0.92, 0.0, 90, None, False)],
        "plinths": [("plinth", 0, 0.75, 0, None, False), ("plinth", -0.95, -0.55, 0, None, False), ("plinth", 0.95, -0.55, 0, None, False)],
        "glass": _backs("glass_case", 1),
        "glass_row": _backs("glass_case", 2),
        "fold": [("sculpture_fold", 0, 0, 0, "paint", False)],
        "stacked": [("sculpture_stack", 0, 0, 0, "paint", False)],
        "seed": [("sculpture_seed", 0, 0, 0, "paint", False)],
        "model": [("campus_model", 0, 0, 0, None, False)],
        "seats": _backs("long_seat", 1),
        "posters": [("poster_stand", -0.52, 0.27, 0, None, False), ("poster_stand", -0.52, -0.27, 180, None, False), ("poster_stand", 0.52, 0.27, 0, None, False), ("poster_stand", 0.52, -0.27, 180, None, False)],
        "work": [*_backs("workbench", 1), ("stool", 0.3, 1.05, 180, (0.10, 0.11, 0.12), True), ("stool", -0.4, -1.05, 0, (0.10, 0.11, 0.12), True), ("printer3d", -0.5, 0.40, 0, None, True, 0.84), ("solder", 0.45, -0.40, 180, None, True, 0.84)],
        "cnc": [("cnc", 0, 0, 0, None, False)],
        "robot": [("robot", 0, 0, 0, None, False)],
        "drill": [("drill_press", -0.45, 0, 0, None, False), ("grinder", 0.35, 0, 0, None, False)],
        "saw": [("band_saw", -0.55, 0, 0, None, False), ("table", 0.65, 0, 0, OAK, False)],
        "island": [("lab_island", 0, 0, 0, None, False), *[("stool", x, y, 0, (0.10, 0.11, 0.12), True) for x, y in ((-0.6, 0.97), (0.5, 0.97), (0.1, -0.97))]],
        "optics": [("optical_table", 0, 0, 0, None, False), ("stool", 0.4, 0.85, 0, (0.10, 0.11, 0.12), True)],
        "crates": [("crate", (i - 0.5) * 0.62, (j - 1) * 0.42, 0, None, False) for i in range(2) for j in range(3)] + [("crate", (i - 0.5) * 0.62, (j - 1) * 0.42, 0, None, True, 0.46) for i, j in ((0, 0), (0, 1), (1, 1))],
        "steel": _backs("steel_table", 1),
        "easels": [("still_life", 0, 0, 0, None, False), *_around("easel", 1.35, (0, 72, 144, 216, 288), None), *_around("stool", 2.0, (0, 72, 144, 216, 288), (0.42, 0.31, 0.20))],
        "quartet": [*_around("chair", 1.15, (0, 90, 180, 270), start=45), *_around("music_stand", 0.55, (0, 90, 180, 270), None, 45)],
        "drums": [("drum_kit", 0, 0, 0, "paint", False), ("amplifier", 1.2, 0, 0, None, False)],
        "diners": [("dining_table", 0, 0, 0, OAK, False), *[("chair", x, y, look, "seat", True) for x, y, look in ((-0.3, 0.68, 180), (0.3, 0.68, 180), (-0.3, -0.68, 0), (0.3, -0.68, 0))]],
    }


LOUNGE = ("tea", "sofas", "ring", "talk", "pair", "benches", "garden", "shelves", "foosball")
FOR = {
    "office": ("pair", "three", "tea", "cases", "talk"), "admin": ("cabinets", "copier", "talk", "benches", "pair", "garden"), "meeting": ("pair", "tea", "shelves", "garden", "copier", "team"), "seminar": ("team", "plan", "shelves", "pair", "teams", "spare"),
    "classroom": ("plan", "team", "spare", "shelves", "three"), "computer": ("screens", "screen_row", "copier", "team"), "graduate": ("tea", "plan", "foosball", "team", "sofas", "cabinets", "ping_pong", "copier", "pair"),
    "lounge": (*LOUNGE, "ping_pong", "pod"), "study": ("teams", "team", "tea", "shelf_row", "journals", "pod", "cases", "garden", "screens", "pair"), "commons": ("plan", "teams", "pod", "sofas", "ring", "shelf_row", "garden", "talk", "tea", "screens"),
    "exhibition": ("plinths", "glass", "glass_row", "fold", "stacked", "seed", "seats", "posters", "model"), "workshop": ("work", "cnc", "drill", "saw", "robot", "stores", "crates", "teams"),
    "lab": ("island", "optics", "team", "cabinets", "plan"), "wetlab": ("island", "stores"), "cleanlab": ("island", "optics"), "storage": ("stores", "crates", "spare", "cabinets", "lockers"), "plant": ("crates", "stores"),
    "club": ("sofas", "foosball", "talk", "ping_pong", "ring", "teams", "tea"), "music": ("quartet", "drums", "talk", "pair"), "art": ("easels", "work", "cases"), "kitchen": ("steel", "crates"),
    "living": ("pair", "tea", "three", "garden"), "dining": ("pair", "three"), "guest": ("pair", "three"),
    "cafe": ("diners", "pair", "talk", "garden", "tea"), "canteen": ("diners", "talk", "benches"), "coffee": ("diners", "pair", "talk", "garden", "tea"), "food_street": ("diners", "talk", "benches", "garden"),
    "corridor": ("benches", "ring", "garden", "posters", "seats", "fold", "journals", "pair", "seed"), "lobby": ("sofas", "ring", "benches", "garden", "seats", "fold", "seed", "posters"), "atrium": ("ring", "garden", "benches", "stacked", "fold", "seats", "sofas", "posters"),
}
CROWD = {"corridor": 0.65, "lobby": 0.65, "atrium": 0.65, "exhibition": 0.45}  # so much more way where many people walk


def _reach(parts: list[tuple]) -> tuple[float, float]:
    """Half the width and depth that a group takes up."""
    x = y = 0.0
    for kind, dx, dy, look, *_ in parts:
        w, d = PIECES[kind].size[:2]
        w, d = (d, w) if round(look / 90) % 2 else (w, d)
        x, y = max(x, abs(dx) + w / 2), max(y, abs(dy) + d / 2)
    return x, y


def _bare(p) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A grid over the room, True where nothing stands and nobody looks or comes in."""
    x0, y0, x1, y1 = p.shape.bounds
    xs, ys = np.arange(x0, x1, STEP), np.arange(y0, y1, STEP)
    free = contains_xy(p.shape, *np.meshgrid(xs, ys, indexing="ij"))
    taken = [b for _, b in p.doors]
    for item, ring, _ in p.items:
        if ring is not None:
            taken.append(ring)
        if not item:
            continue
        x, y = p._point(item[1:3])
        if ring is None and item[3] < 0.05:
            if p.room.kind == "corridor" and p.storey.house.spec.get("directory"):
                # The corridor sets heavy pieces down in the storey's frame, without a local rectangle.
                w, d = PIECES[item[0]].size
                axis = np.array([np.cos(item[4]), np.sin(item[4])])
                c, s = abs(axis @ p.u), abs(axis @ p.n)
                a, b = (c * w * item[5] + s * d * item[6]) / 2, (s * w * item[5] + c * d * item[6]) / 2
                taken.append((x - a, y - b, x + a, y + b))
            else:
                taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))
        if item[0] in SEEN:
            half, far = PIECES[item[0]].size[0] / 2 * item[5], SEEN[item[0]]
            ahead = np.array([-np.sin(item[4]), np.cos(item[4])])
            ahead = np.array([ahead @ p.u, ahead @ p.n])
            ends = np.array([(x, y) + s * half * np.array([-ahead[1], ahead[0]]) + t * far * ahead for s in (-1, 1) for t in (0, 1)])
            taken.append((*ends.min(0), *ends.max(0)))
    for a, b, c, d in taken:
        free[max(0, int(np.floor((a - x0) / STEP))):max(0, int(np.ceil((c - x0) / STEP)) + 1), max(0, int(np.floor((b - y0) / STEP))):max(0, int(np.ceil((d - y0) / STEP)) + 1)] = False
    return xs, ys, np.pad(free, 1)


def _fits(total: np.ndarray, a: int, b: int) -> np.ndarray:
    """Middles around which 2a + 1 by 2b + 1 squares of the grid are free."""
    w, d = 2 * a + 1, 2 * b + 1
    result = np.zeros((total.shape[0] - 1, total.shape[1] - 1), bool)
    if w < total.shape[0] and d < total.shape[1]:
        result[a:a + total.shape[0] - w, b:b + total.shape[1] - d] = total[w:, d:] - total[:-w, d:] - total[w:, :-d] + total[:-w, :-d] == w * d
    return result


def _put(p, parts: list[tuple], x: float, y: float, turn: int) -> None:
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    cover = {"cover": p.pick([p.style["cloth"], *CLOTH]), "paint": p.pick(PAINTS)}
    for kind, dx, dy, look, colour, loose, *z in parts:
        colour = (1, 1, 1) if colour is None else cover.get(colour) or p.style[colour] if isinstance(colour, str) else colour
        p.put(kind, x + c * dx + s * dy, y - s * dx + c * dy, look + turn, colour, z=z[0] if z else 0.0, loose=loose)


# First choice in a public room. Only the usual groups go in the smaller spaces left over.
PUBLIC = {
    "人文社會館": ("new_titles", "journals"), "教育館": ("seminar", "team"), "工程一館": ("prototype", "model"),
    "台達館": ("model", "screens"), "資電館": ("screens", "plan"), "theatre": ("intermission", "posters"),
    "library": ("new_titles", "journals"), "sports": ("team_cups", "intermission"), "canteen": ("intermission", "seats"),
    "engineering": ("model", "posters"), "science": ("posters", "glass"), "teaching": ("seminar", "journals"),
    "chemistry": ("glass", "posters"), "computing": ("screens", "team"), "offices": ("copier", "journals"),
}


def gather(p) -> int:
    """Fill what is bare, the widest places first, never with the same group twice in a row. Returns how many groups were set."""
    names, count = FOR.get(p.room.kind), 0
    if not names or p.shape.area < 14:
        return 0
    way = WAY + CROWD.get(p.room.kind, 0.0)
    order = [names[k] for k in p.turn.permutation(len(names))]
    house = p.storey.house
    if house.spec.get("directory"):
        if p.room.kind == "atrium" and house.kind == "library":
            order = ["new_titles", "intermission", "journals", "posters", "benches", "pair"]
        elif p.room.kind in ("lobby", "corridor", "commons", "lounge") and p.shape.area >= 32:
            options = PUBLIC.get(house.name, PUBLIC.get(house.kind))
            if options:
                order = list(dict.fromkeys([p.pick(options), *order]))
        elif p.room.kind in ("food_street", "canteen") and p.shape.area > 60:
            order.insert(0, "returns")
    for _ in range(1 + int(p.shape.area / 26)):
        if p.chance(0.12):  # some places nobody has thought of
            continue
        xs, ys, free = _bare(p)
        far = distance_transform_cdt(free, "chessboard")
        total = np.pad(free.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        for name in order:
            w, d = _reach(groups()[name])
            first = int(p.turn.integers(2))
            for side in (first, 1 - first):
                a, b = (d, w) if side else (w, d)
                fit = _fits(total, int(np.ceil((a + way) / STEP)), int(np.ceil((b + way) / STEP)))
                if fit.any():
                    break
            else:
                continue
            i, j = np.unravel_index(np.argmax(np.where(fit, far, 0)), far.shape)
            _put(p, groups()[name], float(xs[i - 1]), float(ys[j - 1]), 90 * side + 180 * int(p.turn.integers(2)))
            order.remove(name)
            order.append(name)
            count += 1
            break
        else:
            break
    return count
