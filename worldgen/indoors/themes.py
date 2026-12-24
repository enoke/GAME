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
    "physics": [("普通物理實驗室", ("rolling_board",), ("oscilloscope", "molecule", "globe", "papers")), ("低溫物理實驗室", ("magnet", "vacuum_chamber"), ("oscilloscope", "laptop")), ("表面物理實驗室", ("vacuum_chamber", "rack"), ("oscilloscope", "papers")), ("粒子偵測實驗室", ("rack", "optical_table"), ("oscilloscope", "solder"))],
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


def name(house, level) -> None:
    """Gives the laboratories, clubs and music rooms of a storey a theme, and with it the name on their door."""
    start = zlib.crc32(house.key.encode())
    fields = house.spec.get("fields") or FIELDS.get(house.kind)
    own = house.spec.get("names", {})
    labs = clubs = music = shops = 0
    for room in level.rooms:
        if room.kind in ("lab", "wetlab") and fields:
            field = "chem" if room.kind == "wetlab" and fields[0] not in ("chem", "bio") else fields[(start + level.index + labs) % len(fields)]
            choice = LABS[field]
            k = (start // 7 + level.index * 2 + labs) % len(choice)
            room.theme, label = f"{field} {k}", choice[k][0]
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
            label, room.theme = SHOPS[(start + level.index * 3 + shops) % len(SHOPS)]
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
