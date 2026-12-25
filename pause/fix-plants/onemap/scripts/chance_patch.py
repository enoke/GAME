"""chance_patch.py ROOT [apply]: the chance of the planting hangs on the place alone, so a square and its neighbour, or a scene of its own there, grow the same trees."""
import re, sys
from pathlib import Path
root = Path(sys.argv[1]) / "worldgen"; files = {}
def swap(name, *pairs):
    t = files.get(name) or (root / name).read_text("utf-8")
    for old, new in pairs:
        assert t.count(old) == 1, (name, t.count(old), old)
        t = t.replace(old, new)
    files[name] = t
swap("compose/terrain.py",
("""def _dice(row: np.ndarray, column: np.ndarray, seed: int) -> np.ndarray:
    \"\"\"Normally spread random numbers that depend only on the place, half as wide as usual.\"\"\"
""", """def chance(row: np.ndarray, column: np.ndarray, seed: int) -> np.ndarray:
    \"\"\"Random numbers from 0 to 1 that depend only on the place.\"\"\"
"""),
("""    return (0.5 * ndtri((code >> np.uint64(11)).astype(np.float64) / 2.0**53 * 0.9999 + 0.00005)).astype(np.float32)
""", """    return (code >> np.uint64(11)).astype(np.float64) / 2.0**53


def _dice(row: np.ndarray, column: np.ndarray, seed: int) -> np.ndarray:
    \"\"\"Normally spread, half as wide as usual.\"\"\"
    return (0.5 * ndtri(chance(row, column, seed) * 0.9999 + 0.00005)).astype(np.float32)
"""))
P = "compose/planting.py"
swap(P,
("from scipy.special import ndtr\n", "from scipy.special import ndtr, ndtri\n"),
("from .terrain import _along, _dice, noise, sample\n", "from .terrain import _along, _dice, chance as luck_at, noise, sample\n"),
("""def _company(x: np.ndarray""", """class Dice:
    \"\"\"Chance that hangs on the place alone, to a sixteenth of a metre: two squares of a region that both see a tree make the same of it, and one tree more changes no other. number tells one throw from another.\"\"\"

    def __init__(self, grid: Grid):
        self.grid = grid

    def uniform(self, low: float, high: float, x, y, number: int) -> np.ndarray:
        east, north = self.grid.origin
        return low + (high - low) * luck_at(np.floor((np.asarray(y, float) + north) * 16), np.floor((np.asarray(x, float) + east) * 16), number)

    def normal(self, middle: float, wide: float, x, y, number: int) -> np.ndarray:
        return middle + wide * ndtri(self.uniform(1e-4, 1 - 1e-4, x, y, number))

    def field(self, low: float, high: float, number: int) -> np.ndarray:
        \"\"\"One for every cell of the grid.\"\"\"
        return self.uniform(low, high, self.grid.x()[None, :], self.grid.y()[:, None], number).astype(np.float32)

    def spots(self, step: float, spread: float, number: int) -> tuple[np.ndarray, np.ndarray]:
        \"\"\"One place in every cell of a coarser net that lies the same in all squares.\"\"\"
        lines = []
        for start in np.array(self.grid.origin) - self.grid.half:
            first = np.ceil(start / step)
            lines.append((np.arange(first, np.floor((start + 2 * self.grid.half) / step)) + 0.5) * step - start - self.grid.half)
        x, y = (v.ravel() for v in np.meshgrid(*lines))
        return x + step * self.uniform(-spread, spread, x, y, number), y + step * self.uniform(-spread, spread, x, y, number + 1)


def _company(x: np.ndarray"""),
("high * dice.uniform(0.7, 1.05, len(here))", "high * dice.uniform(0.7, 1.05, x[here], y[here], 1)"),
("dice.uniform(), _metres(item[\"tags\"])", "float(luck_at(*np.floor(np.array(item.get(\"spot\", item[\"points\"][0][:2])) * 16)[::-1], 2)), _metres(item[\"tags\"])"),
("            result += [(x, y, number, tall, luck, np.nan) for x, y in spots + dice.normal(0, 0.4, (len(spots), 2))]\n",
 "            result += [(x, y, number, tall, luck, np.nan) for x, y in spots + np.column_stack([dice.normal(0, 0.4, *spots.T, k) for k in (3, 4)])]\n"),
("dice.uniform(0, 1.5, leaves.shape).astype(np.float32)", "dice.field(0, 1.5, 5)"),
("dice.uniform(0, 0.4, wood.shape)", "dice.field(0, 0.4, 6)"),
("""        new = np.column_stack([column * grid.spacing - grid.half, grid.half - row * grid.spacing]) + dice.uniform(-0.4, 0.4, (len(row), 2)) * grid.spacing
""", """        new = np.column_stack([column * grid.spacing - grid.half, grid.half - row * grid.spacing])
        new = new + np.column_stack([dice.uniform(-0.4, 0.4, *new.T, k) for k in (7, 8)]) * grid.spacing
"""),
("dice.integers(0, near.shape[1], len(new))]", "(dice.uniform(0, 1, *new.T, 9) * near.shape[1]).astype(int)]"),
("dice.uniform(0.6, 0.95, len(new))", "dice.uniform(0.6, 0.95, *new.T, 10)"),
("""    step = 2.3
    side = int(2 * grid.half / step)
    gx, gy = np.meshgrid(np.arange(side), np.arange(side))
    x = -grid.half + (gx.ravel() + 0.5 + dice.uniform(-0.45, 0.45, side * side)) * step
    y = grid.half - (gy.ravel() + 0.5 + dice.uniform(-0.45, 0.45, side * side)) * step
""", """    x, y = dice.spots(2.3, 0.45, 11)
"""),
("dice.uniform(0, 1, len(x)) < 0.9 * chance", "dice.uniform(0, 1, x, y, 13) < 0.9 * chance"),
("""    side = int(2 * grid.half / STEP)
    gx, gy = np.meshgrid(np.arange(side), np.arange(side))
    x = -grid.half + (gx.ravel() + 0.5 + dice.uniform(-0.42, 0.42, side * side)) * STEP
    y = grid.half - (gy.ravel() + 0.5 + dice.uniform(-0.42, 0.42, side * side)) * STEP
""", """    x, y = dice.spots(STEP, 0.42, 14)
"""),
("dice.uniform(0, 1, len(x)) < chance[row, column]", "dice.uniform(0, 1, x, y, 16) < chance[row, column]"),
("""    step = 3.2
    side = int(2 * grid.half / step)
    gx, gy = np.meshgrid(np.arange(side), np.arange(side))
    x = -grid.half + (gx.ravel() + 0.5 + dice.uniform(-0.45, 0.45, side * side)) * step
    y = grid.half - (gy.ravel() + 0.5 + dice.uniform(-0.45, 0.45, side * side)) * step
""", """    x, y = dice.spots(3.2, 0.45, 17)
"""),
("dice.uniform(0, 1, len(x)) < np.where(hedge, 0.8, chance)", "dice.uniform(0, 1, x, y, 19) < np.where(hedge, 0.8, chance)"),
("def _tones(x, y, at,", "def _tones(x, y, east, north, at,"),
("    side = _company(x, y, 38.0, 911) - 0.5, _company(x, y, 38.0, 912) - 0.5\n", "    side = _company(east, north, 38.0, 911) - 0.5, _company(east, north, 38.0, 912) - 0.5\n"),
("dice.normal(0, 0.17, len(x))", "dice.normal(0, 0.17, x, y, 20)"), ("dice.normal(0, 0.15, len(x))", "dice.normal(0, 0.15, x, y, 21)"),
("_tones(x, y, at, reflect", "_tones(x, y, x + grid.origin[0], y + grid.origin[1], at, reflect"),
("chosen: list[dict] = (), seed: int = 0,\n", "chosen: list[dict] = (),\n"),
("    dice = np.random.default_rng([seed, 77])\n", "    dice = Dice(grid)\n"),
("""        tall = leaves[row, column] * dice.lognormal(0.10, 0.07, len(row))  # the map smooths over the tips
        x, y = (v + dice.uniform(-0.45, 0.45, len(row)) * grid.spacing for v in (column * grid.spacing - grid.half, grid.half - row * grid.spacing))
""", """        x, y = column * grid.spacing - grid.half, grid.half - row * grid.spacing
        tall = leaves[row, column] * np.exp(dice.normal(0.10, 0.07, x, y, 22))  # the map smooths over the tips
        x, y = x + dice.uniform(-0.45, 0.45, x, y, 23) * grid.spacing, y + dice.uniform(-0.45, 0.45, x, y, 24) * grid.spacing
"""),
("luck = np.where(dice.uniform(0, 1, len(x)) < np.where(town, 0.75, 0.45), _company(east, north, 46.0, 901), dice.uniform(0, 1, len(x)))",
 "luck = np.where(dice.uniform(0, 1, x, y, 25) < np.where(town, 0.75, 0.45), _company(east, north, 46.0, 901), dice.uniform(0, 1, x, y, 26))"),
("dice.lognormal(0, 0.17, len(kind))", "np.exp(dice.normal(0, 0.17, x, y, 27))"),
("    turn = dice.uniform(0, 2 * np.pi, len(x))\n", "    turn = dice.uniform(0, 2 * np.pi, x, y, 28)\n"),
("dice.uniform(0.70, 1.0, len(extra))", "dice.uniform(0.70, 1.0, extra[:, 0], extra[:, 1], 29)"),
("dice.uniform(0, 2 * np.pi, len(extra))", "dice.uniform(0, 2 * np.pi, extra[:, 0], extra[:, 1], 30)"),
("dice.uniform(0.9, 1.6, len(x))", "dice.uniform(0.9, 1.6, x, y, 31)"),
("np.where(hedge, 0.0, dice.uniform(0, 1, len(bx)))", "np.where(hedge, 0.0, dice.uniform(0, 1, bx, by, 32))"),
("(dice.uniform(0, 1, len(bx)) < ramp(warm[inside], 7.8, 6.0)), np.where(dice.uniform(0, 1, len(bx)) < 0.7,", "(dice.uniform(0, 1, bx, by, 33) < ramp(warm[inside], 7.8, 6.0)), np.where(dice.uniform(0, 1, bx, by, 34) < 0.7,"),
("dice.lognormal(-0.08, 0.26, len(bx))", "np.exp(dice.normal(-0.08, 0.26, bx, by, 35))"),
("dice.lognormal(-0.25, 0.3, len(mx))", "np.exp(dice.normal(-0.25, 0.3, mx, my, 36))"),
("(turn, dice.uniform(0, 2 * np.pi, len(bx)))", "(turn, dice.uniform(0, 2 * np.pi, bx, by, 37))"),
("t[\"height\"], dice.uniform(0, 2 * np.pi)) for t in court]", "t[\"height\"], dice.uniform(0, 2 * np.pi, t[\"x\"], t[\"y\"], 38)) for t in court]"),
("def tiles(trees: dict[str, np.ndarray], half: float, seed: int = 0) -> list[dict]:", "def tiles(trees: dict[str, np.ndarray], half: float) -> list[dict]:"),
("    dice = np.random.default_rng([seed, 78])\n", ""),
("* 2 + dice.integers(0, 2, len(here))", "* 2 + np.floor((trees[\"x\"] + trees[\"y\"])[here][order] * 37).astype(int) % 2  # one of two shapes, whichever square asks"))
swap("region/square.py", ("land[\"features\"], ", "land[\"features\"], ") if False else ("frame.lat, chosen, seed, frame.lon,", "frame.lat, chosen, frame.lon,"), ("planting.tiles(trees, HALF, seed)", "planting.tiles(trees, HALF)"))
left = [l for l in files[P].splitlines() if re.search(r"dice\.\w+\(", l) and re.search(r"len\((x|bx|row|extra|kind|new)\)\)", l)]
print("left over:", left)
if "apply" in sys.argv:
    for name, t in files.items(): (root / name).write_text(t, "utf-8", newline="\n")
print("fits", sorted(files))
