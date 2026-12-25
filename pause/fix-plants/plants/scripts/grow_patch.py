"""grow_patch.py [check|draft|apply]: thinner and higher pines, banyans and 相思樹 whose stems fork and are fluted, roots of banyans that reached the ground. draft: into S/r2/growth_new.py."""
import sys; from pathlib import Path
R = Path("C:/Users/enoke/Desktop/Program/GAME"); S = Path(__file__).parent
PATCH = {"worldgen/plants/growth.py": [
 ('"pine": Kind("pine", "pine", 14, width=0.62, clear=0.40, trunk=0.016,', '"pine": Kind("pine", "pine", 14, width=0.56, clear=0.52, trunk=0.0118,'),
 ('shade=1.0, swing=0.0, roots: float = 0.0, tile: float = 1.2) -> None:\n    """A stem through the points of path. shade and swing hold for the whole stem or for every point. roots: how far they spread at the foot."""',
  'shade=1.0, swing=0.0, roots: float = 0.0, tile: float = 1.2, flutes: float = 0.05) -> None:\n    """A stem through the points of path. shade and swing hold for the whole stem or for every point. roots: how far they spread at the foot.\n    flutes: how far it is from round, in shares of its radius."""'),
 (' + 0.05 * np.cos(angle * 3 + path[:, 1:2] * 0.6)\n', ' + flutes * (np.cos(angle * 3 + path[:, 1:2] * 0.6 + path[0, 0] * 9) + 0.6 * np.cos(angle * 2 - path[:, 1:2] * 1.3 + path[0, 2] * 9))\n        slope = np.gradient(np.concatenate([wide[:, -2:-1], wide, wide[:, 1:2]], 1), angle[1], axis=1)[:, 1:-1] / wide\n        facing = unit(ring - slope[..., None] * (up[:, None] * np.cos(angle)[None, :, None] - side[:, None] * np.sin(angle)[None, :, None]))\n'),
 ('    wide = np.broadcast_to(np.asarray(radius, float)[:, None], (len(path), sides + 1)).copy()\n', '    wide, facing = np.broadcast_to(np.asarray(radius, float)[:, None], (len(path), sides + 1)).copy(), ring\n'),
 ('normals.append(pick(ring))', 'normals.append(pick(facing))'),
 ('def _branches(points: np.ndarray, parents: np.ndarray, thick: float, thin: float) -> tuple[list, np.ndarray]:\n    """Paths from fork to fork, the thickest child carrying on. Thickness adds up like the wood in a rope."""',
  'def _branches(points: np.ndarray, parents: np.ndarray, thick: float, thin: float, least: np.ndarray) -> tuple[list, np.ndarray]:\n    """Paths from fork to fork, the thickest child carrying on. Thickness adds up like the wood in a rope. least: what the first points have at any rate."""'),
 ('    radius = thin * np.maximum(load, 1) ** (1 / max(power, 1.0))\n', '    radius = thin * np.maximum(load, 1) ** (1 / max(power, 1.0))\n    radius[: len(least)] = np.maximum(radius[: len(least)], least)\n'),
 ('roots if i < kind.stems else 0.0)\n', 'roots if i < kind.stems else 0.0, flutes=0.11 if kind.parts else 0.05)\n'),
 ('    points, parents = [], []\n    step = max(', '    points, parents, least = [], [], []  # least: old wood is thicker than the few leaves of each stem ask for\n    step = max('),
 ('''        points += list(path)
''', '''        points += list(path)
        old = kind.trunk * high * 0.75 * np.interp(np.linspace(0, 1, len(path)), [0, 0.3, 0.75, 1], [1.0, 0.80, 0.42, 0.12]) * (dice.uniform(0.62, 1.0) if kind.parts else 0)
        least += list(old)
        if kind.parts:  # each stem forks once more below the leaves
            k = int(len(path) * dice.uniform(0.42, 0.6))
            turned, out = turned + dice.choice([-1, 1]) * dice.uniform(0.5, 1.0), reach * dice.uniform(0.35, 0.7)
            goal = np.array([np.cos(turned) * out, low + tall * dice.uniform(0.2, 0.5), np.sin(turned) * out])
            limb = _curve(path[k], goal, 0.05 * high, max(4, int(np.linalg.norm(goal - path[k]) / step)))[1:]
            limb[:-1] += gaussian_filter(dice.normal(0, 0.012 * high * min(kind.crooked, 2), (len(limb) - 1, 3)), (0.8, 0))
            parents += [len(points) - len(path) + k] + [len(points) + i for i in range(len(limb) - 1)]
            points += list(limb)
            least += list(old[k] * np.linspace(0.8, 0.2, len(limb)))
'''),
 ('max(0.0045, 0.00045 * high))\n    trunks', 'max(0.0045, 0.00045 * high), np.array(least))\n    trunks'),
 ('''    if kind.parts:  # old wood is thicker than the few leaves of each stem ask for
        for i in range(kind.stems):
            path, wide = paths[i]
            paths[i] = path, np.maximum(wide, kind.trunk * high * np.interp(np.linspace(0, 1, len(path)), [0, 0.3, 0.75, 1], [1.0, 0.8, 0.35, 0.1]))
''', ''),
 ('''    if kind.hanging and level < 2:  # aerial roots of a banyan
''', '''    if kind.hanging:  # Roots of a banyan that have reached the ground become posts beside the stems.
        for i in range(9):
            path, wide = paths[i % kind.stems]
            k = int(np.searchsorted(path[:, 1], high * dice.uniform(0.14, 0.30)))
            if k < len(path):
                top, thick = path[k], high * dice.uniform(0.0016, 0.0042)
                foot = top * [0.9, 0, 0.9] + dice.normal(0, 0.012 * high, 3) * [1, 0, 1]
                line = np.linspace(foot - [0, 0.3, 0], top, 5) + dice.normal(0, 0.004 * high, (5, 3)) * [1, 0, 1]
                line[-1] = top
                _tube(plant, line, thick * np.array([2.0, 1.2, 0.9, 1.0, 1.5]), (6, 4, 3)[level], BARK[kind.bark], 0.5)
    if kind.hanging and level < 2:  # aerial roots
'''),
], "worldgen/plants/__init__.py": [('(0.120, 0.106, 0.088), 0.7)', '(0.098, 0.088, 0.072), 1.0)')]}
if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "check"
    for name, pairs in PATCH.items():
        text = (R / name).read_bytes().decode("utf-8"); crlf = "\r\n" in text; text = text.replace("\r\n", "\n")
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old[:90]); text = text.replace(old, new)
        compile(text, name, "exec"); out = (text.replace("\n", "\r\n") if crlf else text).encode("utf-8")
        if what == "draft": (S / ("root/" + name) if "__init__" not in name else S / "init_grow.py").write_bytes(out); "growth" in name and (S.parent / "r2/growth_new.py").write_bytes(out)
        if what == "apply": (R / name).write_bytes(out)
    print("fits", list(PATCH))
