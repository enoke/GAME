"""places.py ROOT [check|apply]: third round, rules of planting. After grow_patch.py and season.py. Two new kinds, crowns that end at the walls of rooms,
planted groves of one kind, single trees before 固態, 人社二館, 工程一館 and 化學館, and more of the dry lotus in winter."""
import sys; from pathlib import Path
R = Path(sys.argv[1])
PATCH = {
"worldgen/plants/growth.py": [
 ('''        tilt = dice.normal(0, {"cedar": 0.9, "bald_cypress": 0.7, "larch": 0.65}.get(name, 0.50), len(pick))[:, None]
''', '''        tilt = dice.normal(0, {"cedar": 0.9, "larch": 0.9, "fir": 1.2}.get(name, 1.0), len(pick))[:, None]  # twigs hang from a bough, or nothing would be seen of it from the side
'''),
 ('''twigs=2300, cards=560, crooked=1.8, clipped=True),
}''', '''twigs=2300, cards=560, crooked=1.8, clipped=True),
    "terminalia": Kind("linden", "smooth", 11, width=0.74, clear=0.36, trunk=0.0105, lobes=42, flat=0.07, storeys=6, fork=0.97, twigs=1000, cards=270, crooked=0.3),
    "date_palm": Kind("palm", "cedar", 5.5, form="palm", width=0.95, trunk=0.045, cards=30),
}'''),
 ('{"royal_palm": 0.9, "betel": 0.8, "tree_fern": 0.35}[name]', '{"royal_palm": 0.9, "betel": 0.8, "tree_fern": 0.35, "date_palm": 2.9}[name]'),
 ('''    rough = name == "tree_fern"
''', '''    rough = name in ("tree_fern", "date_palm")
'''),
 ('"tree_fern": ([0, 0.15, 1], [1.7, 1.0, 0.8])}[name]', '"tree_fern": ([0, 0.15, 1], [1.7, 1.0, 0.8]), "date_palm": ([0, 0.2, 0.8, 1], [1.15, 1.0, 1.1, 0.7])}[name]'),
 ('"tree_fern": 0.95 - 0.75 * share}[name]', '"tree_fern": 0.95 - 0.75 * share, "date_palm": 1.40 - 1.75 * share}[name]'),
 ('"tree_fern": 1.05}[name]', '"tree_fern": 1.05, "date_palm": 1.45}[name]'),
],
"worldgen/compose/planting.py": [
 ('"alstonia": 0.08, "araucaria": 0.02,', '"alstonia": 0.04, "terminalia": 0.05, "araucaria": 0.02,'),
 ('(r"alstonia|terminalia|黑板樹|欖仁", "alstonia")', '(r"terminalia|欖仁", "terminalia"), (r"alstonia|黑板樹", "alstonia")'),
 ('(r"roystonea|palm|phoenix|', '(r"phoenix|butia|海棗", "date_palm"), (r"roystonea|palm|'),
 ('"alstonia": (-0.02, -0.08, 0.9),', '"alstonia": (-0.02, -0.08, 0.9), "terminalia": (0.10, 0.10, 0.7), "date_palm": (-0.30, 0.05, 0.6),'),
 ('''                shares[here] *= 0.15 / np.maximum(shares[here].sum(1, keepdims=True), 1e-9)
                shares[here, NAMES.index(kind)] += 0.85
''', '''                others = 0.15 * min(1.0, shapely.Polygon(ring).area / 5000)  # a small grove was planted
                shares[here] *= others / np.maximum(shares[here].sum(1, keepdims=True), 1e-9)
                shares[here, NAMES.index(kind)] += 1 - others
'''),
 ('''    single += asked
    if single:
        extra = np.array(single, float)
''', '''    single += asked
    if single:
        extra = np.column_stack([np.array(single, float), np.arange(len(single)) >= len(single) - len(asked)])
'''),
 ('''        ways = np.where(np.isfinite(extra[:, 5])''', '''        placed = extra[:, 6] > 0  # a landmark has chosen their place
        ways = np.where(np.isfinite(extra[:, 5])'''),
 ('''    room, width = at(walls, x, y), np.array([KINDS[n].width for n in NAMES])
''', '''    room, width = at(walls, x, y), np.array([KINDS[n].width for n in NAMES])
    if single:  # steps and low walls beside a tree that a landmark asked for are no house
        room[len(x) - len(placed):][placed] = np.inf
'''),
 ('''    if (wrong := _within(homes, x, y)).any():''', '''    if rooms and len(x):  # nobody has leaves in his room
        which, away = shapely.STRtree([shapely.Polygon(ring) for ring in rooms]).query_nearest(shapely.points(x, y), max_distance=12.0, return_distance=True, all_matches=False)
        limit = np.full(len(x), np.inf)
        limit[which[0]] = 2 * (away + 0.2) / width[kind[which[0]]]
        limit[kind == NAMES.index("hedge")] = np.inf
        stays = limit > 0.5 * tall
        x, y, kind, tall, turn = (v[stays] for v in (x, y, kind, np.minimum(tall, limit), turn))
    if (wrong := _within(homes, x, y)).any():'''),
],
"worldgen/landmarks/__init__.py": [('"alstonia": "黑板樹、小葉欖仁",', '"alstonia": "黑板樹", "terminalia": "小葉欖仁", "date_palm": "布迪椰子、海棗",')],
"worldgen/landmarks/nthu/planting.py": [('"species": "Alstonia scholaris"', '"species": "Terminalia mantaly"')],
"worldgen/landmarks/nycu/planting.py": [
 ('TREES = [("clipped", 598.0, -468.8, 6.2), ("clipped", 601.0, -475.0, 4.2), ("clipped", 596.0, -478.5, 4.8), ("clipped", 605.5, -445.3, 4.4), ("clipped", 609.5, -447.0, 5.2),',
  'TREES = [("clipped", 601.5, -475.6, 6.0), ("clipped", 596.0, -478.5, 4.6), ("clipped", 598.9, -481.2, 4.8), ("clipped", 599.5, -451.8, 4.2), ("clipped", 602.2, -470.1, 5.0), ("clipped", 605.5, -445.3, 4.4), ("clipped", 609.5, -447.0, 5.2),'),
 ('''COURT = ("broadleaf", 281.0, -126.3, 17.0)  # grows through the deck, its crown above the roofs
''', '''COURT = [("broadleaf", 281.0, -126.3, 17.0),  # grows through the deck, its crown above the roofs
         ("date_palm", 526.0, -356.6, 5.2), ("date_palm", 533.2, -356.6, 6.0), ("date_palm", 540.6, -356.6, 5.6), ("date_palm", 552.4, -356.6, 6.2)]  # in the beds of 人社二館
GARDEN_WALK = [(513.0, -347.0), (502.0, -366.0)]  # clipped trees and low hedges along the garden side of the footway before 人社二館
'''),
 ('''         ("banyan", 567.5, -139.0, 11.0)]
''', '''         ("banyan", 567.5, -139.0, 11.0),
         *(("juniper", x, y, high) for x, y, high in ((487, -349.5, 7.0), (491.5, -353, 8.0), (488.5, -357.5, 6.2), (494, -360, 7.4), (497.2, -355.8, 6.4))),
         *(("araucaria", x, y, high) for x, y, high in ((520, -403, 23), (524, -409.5, 25), (528.5, -404, 21), (532, -411, 24), (536, -407, 20)))]
'''),
 ('''    for p in P.K.along(ROW, 4.2):
''', '''    line = P.K.along(GARDEN_WALK, 1.0)
    side = P.K.sideways(line)
    side = side * (-1 if side[0][0] > 0 else 1)  # to the west
    ahead = float(np.arctan2(*(line[-1] - line[0])[::-1]))
    for i in range(1, len(line), 5):
        plant("clipped", *(line[i] + side[i] * 4.4), turn.uniform(3.2, 4.2))
        for k in (i + 2, i + 3):
            if k < len(line):
                x, y = line[k] + side[k] * 2.6 + shift
                result.append({"species": "hedge", "x": float(x), "y": float(y), "height": 1.0, "turn": ahead})
    for p in P.K.along(ROW, 4.2):
'''),
 ('''    species, x, y, high = COURT
    result.append({"species": species, "x": float(x + shift[0]), "y": float(y + shift[1]), "height": high, "court": True})
''', '''    for species, x, y, high in COURT:
        result.append({"species": species, "x": float(x + shift[0]), "y": float(y + shift[1]), "height": high, "court": True})
'''),
],
"worldgen/landmarks/nthu/lake.py": [
 ('some forty stalks, red-brown, most of them broken, with their tips in the water. About 2 m wide."""', 'some thirty stalks, red-brown, most of them broken, with their tips in the water, and rags of leaves. About 2 m wide."""'),
 ('''    n = 38
''', '''    n = 30
'''),
 ('((0.115, 0.046, 0.030), (0.085, 0.036, 0.025), (0.160, 0.085, 0.052))', '((0.190, 0.072, 0.045), (0.140, 0.055, 0.036), (0.230, 0.125, 0.075))'),
 ('side *= 0.0065 / max(', 'side *= 0.010 / max('),
 ('''"lotus_dry", colour, solid=False)
    return m


def _winter(''', '''"lotus_dry", colour, solid=False)
    for i in np.flatnonzero(turn.random(n) < 0.3):  # a crumpled leaf hangs from the bend
        way, long, wide = turn.uniform(0, 2 * np.pi), turn.uniform(0.10, 0.22), turn.uniform(0.05, 0.10)
        out, across = np.array([np.cos(way), np.sin(way), 0]), np.array([-np.sin(way), np.cos(way), 0])
        v = bend[i] + np.array([-across * wide * 0.4, across * wide * 0.4, out * 0.05 + across * wide - (0, 0, long * 0.6), out * 0.05 - across * wide - (0, 0, long * 0.6), -out * 0.02 - (0, 0, long)])
        for faces in ([[0, 1, 2], [0, 2, 3], [3, 2, 4]], [[2, 1, 0], [3, 2, 0], [4, 2, 3]]):
            m.add(v, faces, "lotus_dry", (0.150, 0.080, 0.045), solid=False)
    return m


def _winter('''),
 ('''    crowds = inside(turn.uniform((x0, y0), (x1, y1), (60, 2)))[:22]
    spots = inside(np.concatenate([c + turn.normal(0, turn.uniform(2.0, 4.5), (9, 2)) for c in crowds]))[:150]
''', '''    gx, gy = np.meshgrid(np.arange(x0, x1, 1.9), np.arange(y0, y1, 1.9))
    spots = np.c_[gx.ravel(), gy.ravel()] + turn.uniform(-0.8, 0.8, (gx.size, 2))
    p = turn.uniform(0, 6.3, 3)
    clear = np.sin(spots[:, 0] * 0.21 + p[0]) + np.sin(spots[:, 1] * 0.26 + p[1]) + np.sin((spots[:, 0] + spots[:, 1]) * 0.42 + p[2])
    spots = inside(spots[clear + turn.normal(0, 0.5, len(spots)) < 0.75])  # here and there open water is left
'''),
],
}
if __name__ == "__main__":
    for name, pairs in PATCH.items():
        text = (R / name).read_bytes().decode("utf-8"); crlf = "\r\n" in text; text = text.replace("\r\n", "\n")
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old[:90]); text = text.replace(old, new)
        compile(text, name, "exec")
        if "apply" in sys.argv: (R / name).write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    print("fits", list(PATCH))
