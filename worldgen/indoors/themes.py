"""Who uses a room: laboratories of every field, student clubs, and the habits of people in offices and dormitories.

name() gives a storey its themes when the rooms get their numbers; furnish.py builds the room after them. The choice
follows from the house, the storey and the order of the rooms alone.
"""

from __future__ import annotations

import zlib

# What stands in a laboratory: name, large pieces, what lies on its benches.
LABS: dict[str, list[tuple[str, tuple, tuple]]] = {
    "electronics": [("類比電路實驗室", ("rack",), ("oscilloscope", "solder", "oscilloscope", "papers")), ("電力電子實驗室", ("switchboard", "rack"), ("oscilloscope", "solder", "carton")),
                    ("嵌入式系統實驗室", ("rolling_board",), ("solder", "laptop", "robot_arm", "oscilloscope")), ("射頻量測室", ("rack", "instrument"), ("oscilloscope", "laptop"))],
    "optics": [("雷射光譜實驗室", ("optical_table", "optical_table"), ("oscilloscope", "papers", "laptop")), ("量子光學實驗室", ("optical_table", "rack"), ("oscilloscope", "laptop")),
               ("奈米光子實驗室", ("optical_table", "electron_microscope"), ("microscope", "oscilloscope")), ("光電量測實驗室", ("optical_table", "instrument"), ("oscilloscope", "solder"))],
    "materials": [("薄膜製程實驗室", ("vacuum_chamber", "vacuum_chamber"), ("carton", "papers", "laptop")), ("高溫爐實驗室", ("furnace", "furnace"), ("carton", "test_tubes")), ("電子顯微鏡室", ("electron_microscope", "rack"), ("laptop", "microscope")),
                  ("材料測試室", ("test_machine", "test_machine"), ("papers", "carton")), ("金相實驗室", ("furnace", "test_machine"), ("microscope", "microscope", "flasks"))],
    "robotics": [("機器人實驗室", ("robot", "robot"), ("robot_arm", "laptop", "printer3d")), ("快速成型實驗室", ("cnc", "workbench"), ("printer3d", "printer3d", "carton")), ("控制系統實驗室", ("robot", "rack"), ("oscilloscope", "robot_arm", "laptop")), ("精密機械實驗室", ("mill", "lathe", "drill_press"), ("carton", "papers"))],
    "bio": [("細胞生物實驗室", ("incubator", "deep_freezer", "incubator"), ("microscope", "pipettes", "centrifuge", "test_tubes")), ("斑馬魚房", ("fish_shelf", "fish_shelf"), ("aquarium", "microscope")), ("植物生理實驗室", ("growth_shelf", "growth_shelf"), ("pipettes", "test_tubes", "cactus")),
            ("神經科學實驗室", ("optical_table", "incubator"), ("microscope", "pipettes", "aquarium")), ("解剖學教室", ("skeleton", "skeleton"), ("microscope", "microscope", "papers"))],
    "chem": [("有機合成實驗室", ("deep_freezer",), ("flasks", "flasks", "molecule", "test_tubes")), ("分析化學實驗室", ("instrument", "instrument"), ("flasks", "pipettes", "laptop")), ("手套箱室", ("glove_box", "glove_box"), ("flasks", "test_tubes")),
             ("核磁共振室", ("magnet", "rack"), ("laptop", "test_tubes")), ("觸媒實驗室", ("furnace", "gas_bottle"), ("flasks", "flasks", "test_tubes"))],
    "physics": [("普通物理實驗室", ("rolling_board",), ("oscilloscope", "molecule", "globe", "papers")), ("低溫物理實驗室", ("magnet", "vacuum_chamber"), ("oscilloscope", "laptop")), ("表面物理實驗室", ("vacuum_chamber", "rack"), ("oscilloscope", "papers")), ("天文觀測室", ("telescope", "telescope", "rolling_board"), ("globe", "camera", "laptop", "papers")), ("粒子偵測實驗室", ("rack", "optical_table"), ("oscilloscope", "solder"))],
    "people": [("認知心理實驗室", ("partition", "partition"), ("laptop", "headphones", "papers")), ("語言學實驗室", ("console",), ("headphones", "laptop", "papers")), ("考古標本室", ("skeleton", "gondola"), ("carton", "globe", "papers")), ("運動科學實驗室", ("treadmill", "bike"), ("laptop", "papers"))],
    "code": [("人工智慧實驗室", ("rack", "rack"), ("laptop", "robot_arm", "drink")), ("互動設計實驗室", ("television", "rolling_board"), ("printer3d", "headphones", "laptop")), ("網路系統實驗室", ("rack", "rack"), ("laptop", "solder"))],
}
FIELDS = {"science": ("physics", "optics", "electronics"), "chemistry": ("chem", "chem", "bio"), "engineering": ("robotics", "materials", "electronics"), "computing": ("code", "electronics"), "cleanroom": ("optics", "materials"),
          "teaching": ("people", "physics"), "halls": ("materials", "physics"), "plant": ("chem",), "incubator": ("robotics", "code", "bio")}

# Clubs: name, what stands in their room, what lies on the table, the colour of the sofa.
CLUBS: list[tuple[str, tuple, tuple, tuple]] = [
    ("吉他社", ("guitar", "guitar", "amplifier", "guitar", "music_stand"), ("headphones", "papers", "drink"), (0.22, 0.08, 0.05)),
    ("登山社", ("gear_shelf", "gear_shelf", "tent"), ("kettle", "noodles", "papers"), (0.10, 0.18, 0.10)),
    ("天文社", ("telescope", "rolling_board", "telescope"), ("globe", "laptop", "papers"), (0.05, 0.08, 0.18)),
    ("話劇社", ("costumes", "costumes", "suitcase"), ("papers", "drink", "plush"), (0.30, 0.03, 0.05)),
    ("搖滾樂研究社", ("drum_kit", "amplifier", "guitar", "guitar"), ("headphones", "drink", "snacks"), (0.04, 0.04, 0.045)),
    ("國樂社", ("zither", "zither", "music_stand", "music_stand"), ("tea_set", "papers"), (0.25, 0.10, 0.06)),
    ("圍棋社", ("table", "table"), ("go_board", "go_board", "tea_set"), (0.20, 0.17, 0.12)),
    ("西洋棋社", ("table", "table"), ("chess_board", "chess_board", "drink"), (0.12, 0.13, 0.16)),
    ("攝影社", ("rolling_board", "standing_fan"), ("camera", "camera", "papers", "laptop"), (0.10, 0.10, 0.11)),
    ("動漫社", ("low_shelf", "low_shelf_b", "television"), ("plush", "snacks", "noodles"), (0.30, 0.12, 0.24)),
    ("機器人社", ("robot", "workbench"), ("robot_arm", "solder", "printer3d"), (0.14, 0.16, 0.18)),
    ("熱舞社", ("amplifier", "soft_mats", "amplifier"), ("headphones", "drink", "bottle"), (0.26, 0.05, 0.12)),
    ("自然保育社", ("plant", "plant", "bookcase"), ("aquarium", "cactus", "microscope"), (0.08, 0.17, 0.08)),
    ("廣播電台", ("console", "partition", "partition"), ("headphones", "record_player", "laptop"), (0.08, 0.12, 0.16)),
    ("茶藝社", ("low_table", "low_table", "plant"), ("tea_set", "tea_set", "orchid"), (0.24, 0.17, 0.09)),
    ("桌上遊戲社", ("table", "foosball"), ("chess_board", "snacks", "carton", "go_board"), (0.32, 0.18, 0.05)),
    ("管弦樂團", ("music_stand", "music_stand", "music_stand", "piano"), ("papers", "papers", "bottle"), (0.12, 0.06, 0.05)),
    ("單車社", ("bicycle", "bicycle", "workbench"), ("carton", "bottle", "papers"), (0.12, 0.20, 0.24)),
    ("書法社", ("table", "easel", "easel"), ("papers", "tea_set", "pens"), (0.18, 0.16, 0.13)),
    ("電影社", ("television", "bookcase", "bookcase_b"), ("camera", "snacks", "drink"), (0.20, 0.03, 0.04)),
]
SHOPS = [("便利商店", "market"), ("書局", "books"), ("影印店", "copies"), ("理髮廳", "hair"), ("茶飲店", "drinks"), ("禮品店", "gifts"), ("花店", "flowers")]
MUSIC = [("鋼琴練習室", ()), ("打擊樂室", ("drum_kit",)), ("國樂練習室", ("zither", "music_stand")), ("團練室", ("drum_kit", "amplifier", "guitar", "guitar")), ("錄音室", ("console", "partition"))]
# The plan may leave a private room as large as a hall. Up to so many square metres it stays what it is; above that it
# becomes something for many: middling, large, very large (square metres), and what a long narrow one becomes.
ROOMY: dict[str, tuple] = {
    "dorm": (45, (80, ("dining", "club", "study", "music", "lounge")), (180, ("fitness", "tabletennis", "study", "dance", "lounge")), (1e9, ("commons", "tabletennis", "fitness", "study")), ("study", "club")),
    "office": (52, (90, ("meeting", "seminar", "graduate", "admin", "lounge")), (170, ("graduate", "computer", "classroom", "admin", "exhibition")), (1e9, ("lecture", "commons", "exhibition", "study")), ("graduate", "exhibition")),
    "storage": (62, (110, ("workshop", "exhibition", "graduate")), (200, ("workshop", "study", "exhibition")), (1e9, ("commons", "workshop")), ("exhibition", "graduate")),
    "seminar": (120, (1e9, ("lecture", "classroom", "commons")), ("exhibition",)),
    "meeting": (120, (1e9, ("lecture", "commons", "exhibition")), ("exhibition",)),
    "graduate": (150, (1e9, ("commons", "computer", "study")), ("graduate",)),
    "shower": (60, (1e9, ("fitness", "tabletennis", "lounge")), ("laundry",)),
    "laundry": (60, (1e9, ("lounge", "dining", "study")), ("study",)),
}
RARE = {"lounge": 14, "cafe": 99, "coffee": 99, "exhibition": 25, "workshop": 16, "dance": 20, "art": 20, "lecture": 14, "kitchen": 30, "laundry": 30, "shower": 12, "dining": 25, "study": 16, "clinic": 12, "admin": 14, "meeting": 10, "storage": 9, "music": 14}  # one of these for so many rooms of a storey, unless the house asks for more
USUAL = {"dormitory": ("dorm", "study"), "guesthouse": ("guest", "study"), "canteen": ("shop", "club"), "clubs": ("club", "club"), "museum": ("office", "exhibition"), "sports": ("office", "fitness")}  # what the others become, small and large; elsewhere offices and classrooms
TAUGHT = {"classroom", "lecture", "seminar", "computer", "meeting", "dance", "art"}

# Who lives in a dormitory: what lies on their desk, what stands beside it, what hangs on the wall.
PEOPLE: list[tuple[tuple, tuple, tuple]] = [
    (("books", "books", "desk_lamp", "papers", "tea_set"), ("bookcase", "carton", "plant"), ("wall_chart", "sheet", "sheet")),
    (("headphones", "drink", "noodles", "snacks"), ("small_fridge", "water_box"), ("poster", "poster", "poster")),
    (("headphones", "record_player", "papers"), ("guitar", "keyboard", "amplifier"), ("framed_poster", "poster", "fairy_lights")),
    (("bottle", "trophy", "bottle"), ("rackets", "basketball", "yoga_mat", "water_box"), ("poster", "calendar", "towels")),
    (("electric_pot", "kettle", "noodles", "snacks", "mug"), ("small_fridge", "water_box", "folded_tables"), ("sheet", "calendar", "wall_shelf")),
    (("cactus", "orchid", "aquarium", "cactus"), ("plant", "plant", "shelf_cubes"), ("fairy_lights", "small_picture", "small_picture")),
    (("solder", "printer3d", "robot_arm", "laptop"), ("carton", "carton", "shelf_cubes"), ("wall_chart", "sheet", "sheet")),
    (("pens", "papers", "desk_lamp", "books"), ("easel", "carton"), ("small_picture", "poster", "small_picture", "sheet")),
    (("camera", "laptop", "globe", "helmet"), ("suitcase", "suitcase", "clothes_rail"), ("small_picture", "small_picture", "wall_chart")),
    (("helmet", "bottle", "drink"), ("skateboard", "shoes", "bicycle"), ("poster", "calendar", "poster")),
    (("plush", "plush", "tissue", "mug"), ("clothes_rail", "shelf_cubes", "shoes"), ("mirror", "fairy_lights", "small_picture")),
    (("chess_board", "go_board", "tea_set"), ("low_table", "carton"), ("framed_poster", "calendar")),
]

# How teachers live in their offices: the large thing, what lies about, what stands along the walls, what hangs there.
TEACHERS: list[tuple[str, tuple, tuple, tuple]] = [
    ("sofa", ("orchid", "tea_set", "trophy"), ("plant",), ("small_picture", "small_picture")),
    ("heaps", ("books", "books", "papers"), ("bookcase", "carton"), ("sheet", "sheet", "calendar")),
    ("round", ("go_board", "tea_set", "globe"), ("guitar",), ("small_picture", "calendar")),
    ("board", ("laptop", "papers", "mug"), ("cabinet", "carton"), ("wall_chart", "sheet", "sheet", "sheet")),
    ("plants", ("cactus", "camera", "plush", "mug"), ("plant", "plant", "plant"), ("small_picture", "calendar")),
    ("sofa", ("trophy", "bottle", "helmet"), ("rackets", "bicycle", "yoga_mat"), ("framed_poster", "calendar")),
    ("board", ("mug", "mug", "tea_set", "snacks"), ("coffee_bar", "small_fridge"), ("wall_chart", "small_picture")),
    ("bare", ("papers",), ("cabinet",), ("calendar",)),
    ("moving", ("carton", "books"), ("carton", "carton", "carton", "suitcase"), ()),
    ("round", ("globe", "camera", "books"), ("suitcase", "low_shelf", "telescope"), ("wall_chart", "wall_chart", "small_picture")),
    ("easel", ("pens", "papers", "orchid"), ("easel", "low_shelf"), ("small_picture", "small_picture", "small_picture", "framed_poster")),
    ("night", ("noodles", "headphones", "drink"), ("sleeping_bag", "small_fridge"), ("poster", "sheet", "wall_shelf")),
]

# What one storey has in its corridors and the next one has not: pieces (how many side by side, metres to the next group), and what hangs on the walls.
LANES: dict[str, list[tuple[dict, tuple]]] = {
    "home": [({"lockers": (4, 12.0), "plant": (1, 7.0)}, ("poster", "poster", "sheet")), ({"drying_rack": (2, 9.0), "water_box": (1, 11.0)}, ("sheet", "calendar", "poster")), ({"bicycle": (2, 13.0), "suitcase": (1, 17.0)}, ("poster", "framed_poster")),
             ({"bench": (1, 8.0), "magazines": (1, 21.0)}, ("small_picture", "small_picture", "sheet")), ({"shelf_cubes": (2, 12.0), "plant": (1, 6.0)}, ("framed_poster", "poster", "wall_shelf")), ({"carton": (3, 8.0), "standing_fan": (1, 19.0)}, ("sheet", "sheet", "warning"))],
    "labs": [({"cabinet": (5, 13.0), "carton": (1, 9.0)}, ("wall_chart", "wall_chart", "sheet")), ({"trophy_case": (1, 9.0), "plant": (1, 7.0)}, ("framed_poster", "wall_chart")), ({"gas_bottle": (3, 15.0), "store_shelf": (2, 14.0)}, ("warning", "wall_chart", "sheet")),
             ({"old_screens": (1, 13.0), "chair_stack": (2, 11.0), "carton": (2, 7.0)}, ("sheet", "poster", "wall_chart")), ({"poster_stand": (3, 9.0), "bench": (1, 11.0)}, ("wall_chart",)), ({"instrument": (2, 23.0), "lockers": (3, 15.0)}, ("wall_chart", "small_picture", "warning"))],
    "rest": [({"lockers": (6, 13.0), "bench": (1, 12.0)}, ("poster", "sheet", "poster")), ({"trophy_case": (2, 14.0), "plant": (1, 6.0)}, ("framed_poster", "small_picture")), ({"poster_stand": (2, 8.0), "magazines": (1, 19.0)}, ("poster", "poster", "framed_poster")),
             ({"bookcase": (3, 12.0), "armchair": (2, 11.0)}, ("small_picture", "framed_poster")), ({"piano": (1, 40.0), "bench": (2, 9.0), "plant": (2, 8.0)}, ("small_picture", "small_picture", "poster")), ({"table": (1, 9.0), "low_shelf": (2, 13.0)}, ("small_picture", "wall_chart", "sheet"))],
}


def lane(house, level) -> tuple[dict, tuple]:
    kind = {"dormitory": "home", "guesthouse": "home"}.get(house.kind, "labs" if house.spec.get("fields") or house.kind in FIELDS and house.kind != "teaching" else "rest")
    return LANES[kind][(zlib.crc32(house.key.encode()) + level.index) % len(LANES[kind])]


def habits(house) -> tuple:
    """What people of this house's subject have lying about, wherever they sit."""
    fields = house.spec.get("fields") or FIELDS.get(house.kind) or ()
    return tuple(dict.fromkeys(thing for field in fields for _, _, things in LABS[field] for thing in things if thing != "carton"))


def _rare(house, level) -> None:
    """A long storey hands out its list of rooms several times over: ten kitchenettes and cafes in a row become what a house has many of."""
    from .programme import ROOMS
    own, asked = house.spec.get("names", {}), {}
    for kind, times in house.spec["_floors"].get(level.index, ()):
        asked[kind] = asked.get(kind, 0) + times
    rooms, seen, usual = [r for r in level.rooms if r.group == "room"], {}, USUAL.get(house.kind)
    for room in rooms:
        seen[room.kind] = seen.get(room.kind, 0) + 1
        if room.kind in RARE and room.kind != house.kind and seen[room.kind] > max(asked.get(room.kind, 0), 1 + len(rooms) // RARE[room.kind]):
            area = room.shape.area
            room.kind = "storage" if area < 8 else usual[area >= 40] if usual else "office" if area < 30 else "seminar" if area < 52 else "classroom"
            label = own.get((level.floor, room.kind)) or own.get(room.kind) or ROOMS[room.kind]["name"]
            room.label = label[seen["office"] % len(label)] if isinstance(label, tuple) and "office" in seen else label[0] if isinstance(label, tuple) else label


def _roomy(house, level) -> None:
    """Private rooms as large as halls become what so many square metres are good for, on every storey something else."""
    from .programme import ROOMS
    own, n = house.spec.get("names", {}), zlib.crc32(house.key.encode()) % 7 + level.index
    for room in level.rooms:
        area, (x0, y0, x1, y1) = room.shape.area, room.shape.bounds
        tube = max(x1 - x0, y1 - y0) > 24 and area < 0.5 * max(x1 - x0, y1 - y0) ** 2 / 2 and area / max(x1 - x0, y1 - y0) < 7.5
        if room.group == "room" and tube and room.kind in TAUGHT:  # nobody teaches forty metres away
            options = ("commons", "study", "exhibition")
        elif room.group != "room" or room.kind not in ROOMY or area <= ROOMY[room.kind][0] or (level.floor, room.kind) in own:
            continue
        else:
            _, *sizes, narrow = ROOMY[room.kind]
            options = narrow if room.shape.buffer(-2.2).is_empty else next(kinds for most, kinds in sizes if area <= most)
        room.kind = options[n % len(options)]
        label = own.get((level.floor, room.kind)) or own.get(room.kind) or ROOMS[room.kind]["name"]
        room.label = label[n % len(label)] if isinstance(label, tuple) else label
        n += 1


def name(house, level) -> None:
    """Gives the laboratories, clubs and music rooms of a storey a theme, and with it the name on their door."""
    _rare(house, level)
    _roomy(house, level)
    start = zlib.crc32(house.key.encode())
    fields = house.spec.get("fields") or FIELDS.get(house.kind)
    own = house.spec.get("names", {})
    labs = clubs = music = shops = 0
    for room in level.rooms:
        if room.kind in ("lab", "wetlab") and fields:
            field = "chem" if room.kind == "wetlab" and fields[0] not in ("chem", "bio") else fields[(start + level.index + labs) % len(fields)]
            choice = LABS[field]
            k = (start // 7 + level.index * 2 + labs) % len(choice)
            field, k = next(((f, j) for f, themes in LABS.items() for j, theme in enumerate(themes) if theme[0] == room.label), (field, k))  # a house may name what it wants
            room.theme, label = f"{field} {k}", LABS[field][k][0]
            labs += 1
        elif room.kind == "club":
            k = (start + level.index * 5 + clubs) % len(CLUBS)
            room.theme, label = str(k), CLUBS[k][0]
            clubs += 1
        elif room.kind == "music":
            k = (start + level.index + music) % len(MUSIC)
            room.theme, label = str(k), MUSIC[k][0]
            music += 1
        elif room.kind == "shop":
            wanted = [q for q in SHOPS if q[1] in house.spec.get("shops", ())] or SHOPS
            label, room.theme = wanted[(start + level.index * 3 + shops) % len(wanted)]
            shops += 1
        else:
            continue
        if room.kind not in own and (level.floor, room.kind) not in own:
            room.label = label


def lab(room) -> tuple:
    field, _, k = room.theme.partition(" ")
    return LABS[field][int(k)] if field in LABS else ("", (), ())


def club(room) -> tuple:
    return CLUBS[int(room.theme)] if room.theme else CLUBS[0]


def music(room) -> tuple:
    return MUSIC[int(room.theme)] if room.theme else MUSIC[0]
