from pathlib import Path
v=Path(__file__).parent
def change(file,*pairs):
    path=v/'next/worldgen/indoors'/file
    old=s=path.read_text('utf8')
    for a,b in pairs:
        assert s.count(a)==1,(file,a[:60],s.count(a))
        s=s.replace(a,b)
    compile(s,file,'exec')
    assert path.read_text('utf8')==old
    path.write_text(s,'utf8',newline=chr(10))

change('places_nthu.py',(
'    spots = []\n    high = min(2.39, p.high - 0.08)', '''    rows = _destinations(house)
    title = house.spec["directory"]
    spots = []
    high = min(2.39, p.high - 0.08)'''),
('''                if low < high + 0.04 and top > 0.76:''','''                bottom = high - min(0.30, (width - 0.14) / len(title)) - 0.23 - 0.157 * len(rows)
                if low < high + 0.04 and top > max(0.76, bottom):'''),
('''    if not spots:
        return
    _, k, s, width = min(spots)
    a, u, n, _, taken = p.hung[k]
    w = width / 2
    taken.append((s - w - 0.05, s + w + 0.05, 0.76, high + 0.04))
    world = lambda v: p.u * v[0] + p.n * v[1]
    frame = (p.o + world(a + u * s), world(u), world(n))''','''    world = lambda v: p.u * v[0] + p.n * v[1]
    if spots:
        _, k, s, width = min(spots)
        a, u, n, _, taken = p.hung[k]
        taken.append((s - width / 2 - 0.05, s + width / 2 + 0.05, 0.76, high + 0.04))
        frame = (p.o + world(a + u * s), world(u), world(n))
    else:
        # The shops in 水木 open on glass. Hang the board from two rods above the aisle.
        if p.room.kind != "food_street" or p.high < 3.03 or len(rows) > 4:
            return
        width, high = 1.92, p.high - 0.09
        gate = next(w for w in level.ways if w.style == "entrance" and any(i >= 0 and level.rooms[i] is p.room for i in w.rooms))
        along = np.array(gate.along)
        front = np.array([-along[1], along[0]])
        if p.inner.contains(Point(gate.place + front * 0.9)):
            along, front = -along, -front
        for distance in (2.8, 3.4, 2.3, 1.7):
            c = gate.place - front * distance
            if not p.inner.covers(Point(c).buffer(1.05)):
                continue
            if all(abs((np.asarray(lamp[:2]) - c) @ front) > 0.76 or abs((np.asarray(lamp[:2]) - c) @ along) > 1.56 for lamp in p.storey.lamps):
                frame = (c, along, front)
                break
        else:
            return
    w = width / 2'''),
('''    rows = _destinations(house)
    title = house.spec["directory"]
    size = min(0.30, (width - 0.14) / len(title))
    lip = high - size - 0.14
    pitch = min(0.157, (lip - 0.82) / max(len(rows), 1))
    base = lip - pitch * len(rows)
    panel(-w, w, 0.001, 0.039, base - 0.035, high, STEEL, "metal")''','''    size = min(0.30 if spots else 0.16, (width - 0.14) / len(title))
    lip = high - size - 0.14
    pitch = min(0.157 if spots else 0.104, (lip - (0.82 if spots else 2.32)) / max(len(rows), 1))
    base = lip - pitch * len(rows)
    if not spots:
        for x in (-0.65, 0.65):
            sheet.box((x - 0.012, 0.009, high), (x + 0.012, 0.033, p.high), STEEL, "metal", frame=frame)
    sheet.box((-w, 0.001, base - 0.035), (w, 0.039, high), STEEL, "metal", frame=frame)'''),
('''            if kind == "hall":
                # Thin timber''','''            if kind == "hall":
                # Grilles in the continuous soffit below the first gallery.
                for s0, s1, z0, z1 in holes(long, 2.71, 3.03, openings):
                    if s1 - s0 < 1.6 or z1 - z0 < 0.28:
                        continue
                    sheet.box((s0, 0, z0), (s1, 0.052, z1), STEEL, "metal", frame=(o, x, y), sides="xXYzZ")
                    for start in np.arange(s0 + 0.25, s1 - 0.75, 3.5):
                        end = min(start + 2.64, s1 - 0.22)
                        for z in z0 + np.arange(4) * 0.048 + 0.047:
                            sheet.box((start, 0.052, z), (end, 0.055, z + 0.028), DARK, "paint", frame=(o, x, y), sides="Y")
                # Thin timber'''),
('''        for sign in (-1, 1):
            p.put("office_chair", *at(long * 0.50 + sign * 0.59, across - 0.77), look + 180, (0.05, 0.05, 0.055))
            if across > 13:''','''        for sign in (-1, 1):
            if across > 13:'''))
change('groups.py',(
'    if house.spec.get("directory"):\n        if p.room.kind in ("lobby",', '''    if house.spec.get("directory"):
        if p.room.kind == "atrium" and house.kind == "library":
            order = ["new_titles", "intermission", "journals", "posters", "benches", "pair"]
        elif p.room.kind in ("lobby",'''))
change('places_library.py',('''    for sign in (-1, 1):
        put("poster_stand", sign * 2.31, -3.47, 180 + sign * 8, gap=0.14)''','''    put("poster_stand", 1.98, -3.28, 188, gap=0.14)'''))

