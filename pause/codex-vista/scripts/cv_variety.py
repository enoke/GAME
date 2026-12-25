from pathlib import Path
v=Path(__file__).parent
p=v/'cv_front.py'
t=p.read_text('utf8')
a='''update('worldgen/indoors/furnish.py',['''
b="""update('worldgen/indoors/furnish.py',[
('        colour = self.tone(kind, colour)', '''        if self.storey.house.spec.get("directory") and self.room.kind in ("lecture", "classroom", "seminar", "graduate"):
            if kind in ("tablet_chair", "slat_chair", "chair", "office_chair") and self.chance(0.14):
                # A few replacements from a different batch.
                colour = self.pick(BOARDS if kind == "tablet_chair" else SLATS if kind == "slat_chair" else SEATS)
        colour = self.tone(kind, colour)'''),"""
assert t.count(a)==1
t=t.replace(a,b)
t+="""
update("worldgen/indoors/groups.py",[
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
"""
compile(t,'cv_front.py','exec')
p.write_text(t,'utf8')
p=v/'cv_stage.py'
s=p.read_text('utf8').replace("'fittings','furnish')","'fittings','furnish','groups')")
p.write_text(s,'utf8')

