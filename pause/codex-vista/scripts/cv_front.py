from pathlib import Path
v=Path(__file__).parent

def update(file, pairs):
    f=v/'next'/file
    old=t=(v/'basecv'/file).read_text("utf8")
    for a,b in pairs:
        assert t.count(a)==1,(file,a[:50])
        t=t.replace(a,b)
    compile(t,file,'exec')
    last=v/('prev_'+f.name)
    assert f.read_text("utf8") in (old,t,last.read_text("utf8") if last.exists() else old)
    if t!=f.read_text("utf8"):
        f.write_text(t,'utf8',newline='\n')
    last.write_text(t,'utf8',newline='\n')

update('worldgen/landmarks/nthu/rooms.py',[
('    return LABELS.get(name, name), kind, own','''    title = LABELS.get(name, name)
    if kind not in ("dormitory", "house", "flats", "parking", "shed", "plant", "booth"):
        own = dict(own, directory="人文社會學院" if title == "人文社會館" else title)
    return title, kind, own'''),
('        return name or "教職員宿舍", kind, {}','''        return name or "教職員宿舍", kind, ({"directory": name} if name and kind == "teaching" else {})'''),
('    return name or ("辦公室" if shape.area < 400 else "研究室"), "offices" if shape.area < 400 else "science", {}','''    title = name or ("辦公室" if shape.area < 400 else "研究室")
    return title, "offices" if shape.area < 400 else "science", {"directory": title}''')])

update('worldgen/indoors/fittings.py',[
('def _ceiling(p) -> str:', '''    if whole and p.storey.house.spec.get("directory"):
        _wear(p, kind)


''' + (v/'cv_wear.txt').read_text("utf8").strip()+chr(10)*3+'def _ceiling(p) -> str:'),
('    whole = not p.part\n','''    whole = not p.part
    if whole and p.storey.house.spec.get("directory") and not getattr(p.storey, "directory", False):
        from .places_nthu import directory
        directory(p)
''')])
update('worldgen/indoors/furnish.py',[
('''        if zones:
            continue''', '''        if zones:
            if storey.house.spec.get("directory") and not getattr(storey, "directory", False) and any(
                    w.style == "entrance" and i in w.rooms for w in storey.level.ways):
                # A counter or an aisle may end at a zone boundary. Only the outer wall can hold a sign.
                from .places_nthu import directory
                hall = Place(storey, i, turn, style)
                hall.items = [item for part, _ in zones for item in part.items]
                directory(hall)
            continue'''),
('        colour = self.tone(kind, colour)', '''        if self.storey.house.spec.get("directory") and self.room.kind in ("lecture", "classroom", "seminar", "graduate"):
            if kind in ("tablet_chair", "slat_chair", "chair", "office_chair") and self.chance(0.14):
                # A few replacements from a different batch.
                colour = self.pick(BOARDS if kind == "tablet_chair" else SLATS if kind == "slat_chair" else SEATS)
        colour = self.tone(kind, colour)'''),
('    placed: list[tuple[np.ndarray, str]] = []','''    gates = [w.place for w in level.ways if w.style == "entrance" and any(i >= 0 and level.rooms[i] is p.room for i in w.rooms)]
    showcase = gates and p.storey.house.spec.get("directory") and p.storey.house.kind not in ("canteen", "offices") and not narrow
    if showcase:
        every["trophy_case"] = (1, float("inf"))
        order = ["trophy_case", *(k for k in order if k != "trophy_case")]
    placed: list[tuple[np.ndarray, str]] = []'''),
('''        for a, b, long in edges:
            u = (b - a) / long
            n = np.array([-u[1], u[0]])
            windowed''','''        display = showcase and kind == "trophy_case"
        walls = sorted(edges, key=lambda e: min(np.linalg.norm((e[0] + e[1]) / 2 - g) for g in gates)) if display else edges
        for a, b, long in walls:
            if display and kind in last:
                break
            u = (b - a) / long
            n = np.array([-u[1], u[0]])
            windowed'''),
('                near = [away for away in (np.hypot(*(c - q)) for q in last.get(kind, ())) if away < pause]', '''                if display and min(np.linalg.norm(c - g) for g in gates) > 8:
                    continue
                near = [away for away in (np.hypot(*(c - q)) for q in last.get(kind, ())) if away < pause]'''),
('                room = 1.25 if kind != "notice_board" and kind != "extinguisher" else 1.0','''                room = 1.8 if display else 1.25 if kind not in ("notice_board", "extinguisher") else 1.0''')])

pairs=[('from shapely.geometry import Point','from shapely.geometry import Point, Polygon'),('def _faces(p, wall)' ,(v/'cv_directory.txt').read_text('utf8').rstrip()+'\n    p.storey.directory = True\n\n\ndef _faces(p, wall)')]
if (v/'cv_atrium.txt').exists():
    t=(v/'basecv/worldgen/indoors/places_nthu.py').read_text('utf8')
    pairs.append((t[t.index('    for s in np.arange(1.5, long - 5'):t.index('def food_street')],(v/'cv_atrium.txt').read_text('utf8').rstrip()+'\n\n\n'))
t=(v/'basecv/worldgen/indoors/places_nthu.py').read_text('utf8')
pairs.append(('else "hall" if room.group == "hall" else room.kind', 'else room.kind if room.kind in ("auditorium", "study", "void") else "hall" if room.group == "hall" else room.kind'))
pairs.append((t[t.index('            if kind == "hall":', t.index('def atrium')):t.index('            elif kind in ("auditorium", "study", "void")')],(v/'cv_frame.txt').read_text('utf8').rstrip()+chr(10)))
update('worldgen/indoors/places_nthu.py',pairs)


update("worldgen/indoors/groups.py",[
('            taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))','''            if p.room.kind == "corridor" and p.storey.house.spec.get("directory"):
                # The corridor sets heavy pieces down in the storey's frame, without a local rectangle.
                w, d = PIECES[item[0]].size
                axis = np.array([np.cos(item[4]), np.sin(item[4])])
                c, s = abs(axis @ p.u), abs(axis @ p.n)
                a, b = (c * w * item[5] + s * d * item[6]) / 2, (s * w * item[5] + c * d * item[6]) / 2
                taken.append((x - a, y - b, x + a, y + b))
            else:
                taken.append((x - 0.25, y - 0.25, x + 0.25, y + 0.25))'''),
('        "ring": [("ring_sofa",', '''        "new_titles": [("book_table", 0, 0, 0, None, False), ("poster_stand", -1.35, 0, 0, None, False)],
        "seminar": [("rolling_board", 0, 0.72, 180, None, False), ("bench", 0, -0.66, 0, None, False)],
        "prototype": [("robot", -0.55, 0, 0, None, False), ("poster_stand", 0.83, 0, 0, None, False)],
        "team_cups": [("trophy_case", 0, 0.24, 0, None, False), ("bench", 0, -0.26, 180, None, False)],
        "returns": [("tray_cart", -0.54, 0, 0, None, False), ("bins", 0.36, -0.11, 0, None, False)],
        "intermission": [("planter", 0, 0, 0, None, False), ("bench", 0, 0.66, 0, None, False), ("bench", 0, -0.66, 180, None, False)],
        "ring": [("ring_sofa",'''),
('def gather(p) -> int:', '''# First choice in a public room. Only the usual groups go in the smaller spaces left over.
PUBLIC = {
    "人文社會館": ("new_titles", "journals"), "教育館": ("seminar", "team"), "工程一館": ("prototype", "model"),
    "台達館": ("model", "screens"), "資電館": ("screens", "plan"), "theatre": ("intermission", "posters"),
    "library": ("new_titles", "journals"), "sports": ("team_cups", "intermission"), "canteen": ("intermission", "seats"),
    "engineering": ("model", "posters"), "science": ("posters", "glass"), "teaching": ("seminar", "journals"),
    "chemistry": ("glass", "posters"), "computing": ("screens", "team"), "offices": ("copier", "journals"),
}


def gather(p) -> int:'''),
('    order = [names[k] for k in p.turn.permutation(len(names))]', '''    order = [names[k] for k in p.turn.permutation(len(names))]
    house = p.storey.house
    if house.spec.get("directory"):
        if p.room.kind in ("lobby", "corridor", "commons", "lounge") and p.shape.area >= 32:
            options = PUBLIC.get(house.name, PUBLIC.get(house.kind))
            if options:
                order = list(dict.fromkeys([p.pick(options), *order]))
        elif p.room.kind in ("food_street", "canteen") and p.shape.area > 60:
            order.insert(0, "returns")''')])
