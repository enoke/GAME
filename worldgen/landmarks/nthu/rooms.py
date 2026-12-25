"""What the buildings of the campus are used for, and how the rooms lie in those that people know.

The kinds are those of worldgen/indoors/programme.py. Uses come from the pages of the university and of its institutes.
"""

from __future__ import annotations

import numpy as np

DORMITORIES = ("清齋", "儒齋", "學齋", "鴻齋", "碩齋", "新齋", "仁齋", "實齋", "信齋A", "信齋B", "信齋C", "禮齋", "義齋", "誠齋", "華齋", "善齋", "明齋", "平齋", "雅齋", "靜齋", "慧齋", "文齋")



def _library() -> dict:
    """旺宏館 after the maps of its storeys and the pictures in the library's own tour. Places count in metres along
    the long back of the white house from its western corner, and down from there towards the oval."""
    corner, along, down = np.array([-43.0, 552.0]), np.array([0.628, 0.778]), np.array([0.778, -0.628])
    at = lambda *points: [tuple(corner + along * a + down * d) for a, d in points]
    area = lambda level, kind, a0, a1, d0, d1, **style: dict(level=level, kind=kind, ring=at((a0, d0), (a1, d0), (a1, d1), (a0, d1)), **({"style": style} if style else {}))
    curve = [(24, 26), (36, 26), (54, 44), (64, 71), (56, 74), (46, 50), (33, 34), (24, 34)]  # the strip behind the curved front
    oval = lambda start, end, count: [(17 + 25.0 * np.cos(t), 525.5 + 17.0 * np.sin(t)) for t in np.radians(np.linspace(start, end, count))]  # long straight sides, so that doors fit
    split = lambda west: oval(121, 239, 6) if west else oval(-121, 121, 11)
    grey, red = (0.10, 0.10, 0.115), (0.34, 0.03, 0.03)
    names = {"seminar": "討論室", "carrel": "研究小間", (1, "library_desk"): "聯合櫃臺　知識集　輕學區", (2, "periodicals"): "期刊區　電腦共學區　校史展示區", (3, "media"): "視聽區　發呆區", (3, "meeting"): "團體聆賞室", (3, "music"): "音訊處理室",
             (4, "stacks"): "中文圖書　清華書房", (5, "stacks"): "中文圖書　閱覽區", (6, "stacks"): "西文圖書　安靜閱讀區", "study": "夜讀區", "auditorium": "國際會議廳", "atrium": "玻璃中庭", (7, "admin"): "行政中心"}
    return dict(
        open=("library_desk", "periodicals", "media", "stacks", "stacks", "stacks", None), strip=9.4, side=309, wash=2, pillar="pillar", grid=8.0, names=names,
        style=dict(lamps=True, seat=(0.60, 0.59, 0.56), cloth=(0.13, 0.13, 0.145), top=(0.50, 0.37, 0.23)),
        looks={1: dict(floor="slate", ceiling="paint"), 2: dict(floor="planks"), 3: dict(floor="planks", ceiling="paint"), 4: dict(floor="planks", ceiling="slats"), 5: dict(floor="planks", ceiling="slats"), 6: dict(floor="planks", ceiling="slats"),
               "atrium": dict(floor="slate", ceiling="louvres"), "carrel": dict(floor="planks"), "study": dict(wall="brick")},
        rooms=[dict(level=1, kind="study", ring=split(True)), dict(level=1, kind="auditorium", tall=2, ring=split(False)), *(dict(level=k, kind="void", ring=split(True)) for k in (2, 3, 4)), *(dict(level=k, kind="void", ring=split(False)) for k in (3, 4)),
               dict(level=1, kind="atrium", tall=4, ring=[(-17, 533), (-8.6, 544.4), (3.7, 558.7), (24, 561.7), (52, 552.7), (62, 540), (62, 500), (-20, 500)])],
        floors={1: [("admin", 3), ("storage", 1), ("meeting", 1)], 2: [("computer", 1), ("seminar", 3), ("admin", 2)], 3: [("music", 2), ("meeting", 3), ("seminar", 3), ("admin", 1)], 4: [("seminar", 2), ("admin", 3)], 5: [("carrel", 9), ("seminar", 2)], 6: [("carrel", 9), ("seminar", 2)],
                7: [("admin", 2), ("meeting", 2), ("office", 4), ("lounge", 1)]},
        zones=[area(1, "service", 4, 24, 10, 20), area(1, "exhibition", 4, 26, 21, 32), area(1, "display", 29, 48, 11, 30), area(1, "commons", 52, 84, 10, 38), area(1, "lounge", 56, 84, 40, 52, cloth=red), area(1, "coffee", 56, 84, 54, 72),
               area(2, "terminals", 3, 23, 10, 32), dict(level=2, kind="exhibition", ring=at(*curve)), area(2, "periodicals", 38, 84, 10, 34), area(2, "stacks", 64, 84, 46, 72),
               area(3, "terminals", 3, 22, 10, 32), area(3, "media", 26, 58, 10, 31), area(3, "stacks", 60, 76, 11, 40), area(3, "outlook", 77, 84, 10, 40, cloth=grey), area(3, "pods", 60, 84, 43, 72),
               area(4, "stacks", 58, 84, 10, 44), dict(level=4, kind="brink", ring=at(*curve)), area(4, "commons", 26, 56, 10, 25, cloth=red), area(4, "reading", 3, 22, 10, 32), area(4, "display", 65, 83, 52, 70),
               area(5, "stacks", 28, 54, 10, 25), area(5, "stacks", 58, 84, 10, 44), dict(level=5, kind="brink", ring=at(*curve)), area(5, "reading", 3, 22, 10, 32), area(5, "reading", 65, 84, 46, 72),
               area(6, "stacks", 28, 84, 10, 25), area(6, "stacks", 60, 84, 27, 46), dict(level=6, kind="brink", ring=at(*curve)), area(6, "reading", 3, 22, 10, 32), area(6, "reading", 65, 84, 48, 72)])


def _storeys(*rows: str) -> dict:
    """The rooms of every storey from the first one up, in the order in which they are handed out: "lab*2 office"."""
    return {k + 1: [(kind, int(times or 1)) for kind, _, times in (word.partition("*") for word in row.split())] for k, row in enumerate(rows)}


ALL = range(1, 12)
# After the list of the housing office (sthousing.site.nthu.edu.tw, August 2026): beds in a room, metres between its walls, whether two rooms share a bathroom,
# whether there is a lift, the storeys with a lounge and those with a 齋K, where people study. The storeys themselves are counted in buildings.py.
# Then the bedrooms of a storey, which the number of beds gives, the share of them for one alone, and up to which storey men live there.
LISTED = {"明齋": (2, 2.74, False, False, (1,), (), 60, 0.0, 3), "平齋": (2, 2.78, False, False, (1,), (), 60, 0.4, 3), "清齋": (2, 3.5, True, True, ALL, (), 60, 0.3, 10), "華齋": (4, 3.2, False, False, (1,), (), 60, 0.0, 3), "誠齋": (4, 3.33, False, False, (1,), (), 60, 0.0, 3),
          "義齋": (4, 3.3, False, False, (2,), (3, 4), 19, 0.0, 4), "新齋": (4, 3.33, True, True, (1,), (1,), 27, 0.0, 4), "禮齋": (4, 3.32, False, False, (2,), (4,), 60, 0.0, 4), "仁齋": (4, 3.25, False, False, (1,), (1,), 18, 0.0, 3),
          "實齋": (2, 3.06, False, False, (1, 3), (3, 4, 5), 60, 0.0, 0), "碩齋": (2, 3.95, False, False, (1, 4), (1,), 60, 0.0, 5), "學齋": (2, 2.98, True, True, ALL, (), 60, 0.25, 0), "儒齋": (2, 2.98, True, True, ALL, (), 60, 0.0, 0),
          "文齋": (4, 3.38, False, True, (1,), (1,), 17, 0.0, 0), "靜齋": (4, 3.34, False, False, (2,), (1,), 10, 0.0, 0), "慧齋": (4, 3.45, False, False, (1,), (), 60, 0.0, 0)}
# Seen on the photographs behind the list: laminate, chairs, doors in the washrooms storey by storey, curtains, fronts of the kitchen, floor of the bedrooms, stairs of shelves to the beds, what runs along the ceilings, doors of the bedrooms and their frames, panes above them, where the meters hang, showers with grain, where the desks of the 齋K stand. "wash" is a trough of tiles where the bathrooms are shared.
_BLUE, _TEAL, _SMOKE, _MESH = ("shell_chair", (0.02, 0.10, 0.42)), ("shell_chair", (0.01, 0.20, 0.17)), ("shell_chair", (0.09, 0.17, 0.26)), ("office_chair", (0.03, 0.035, 0.045))
_SKY, _PINK, _LIME, _CHALK, _MOSS = (0.08, 0.21, 0.48), (0.50, 0.26, 0.25), (0.33, 0.50, 0.08), (0.58, 0.57, 0.52), (0.26, 0.32, 0.20)
_WARM, _PALE = dict(loft="loft_warm", top=(0.42, 0.215, 0.095)), dict(loft="loft_bed", top=(0.47, 0.37, 0.275))
_CREAM, _JAMB = (0.60, 0.545, 0.44), (0.44, 0.40, 0.31)
SEEN = {"誠齋": dict(_PALE, door="louvre", chairs=(_BLUE, _BLUE, _SMOKE), stalls=(_SKY,), curtain=(0.10, 0.16, 0.24), fronts=(0.58, 0.57, 0.54)),
        "仁齋": dict(_PALE, door="louvre", jamb=_JAMB, chairs=(_TEAL, _BLUE), stalls=(_PINK, _LIME, _CHALK), curtain=(0.05, 0.09, 0.17), fronts=(0.40, 0.38, 0.18)),
        "新齋": dict(_PALE, door="cherry", steps=True, chairs=(_SMOKE,), stalls=(_CHALK,), curtain=(0.52, 0.46, 0.33), fronts=(0.22, 0.36, 0.33), floor="tiles"),
        "清齋": dict(_PALE, door="cherry", steps=True, chairs=(_MESH,), stalls=(_CHALK,), curtain=(0.26, 0.25, 0.22), fronts=(0.47, 0.37, 0.275), corridor="panel"),
        "雅齋": dict(_WARM, wall=_CREAM, door="cream", panes=True, chairs=(_TEAL,), stalls=(_MOSS, _CHALK), curtain=(0.14, 0.20, 0.31), fronts=(0.20, 0.03, 0.035)),
        **dict.fromkeys(("明齋", "平齋"), dict(_WARM, floor="lino", door="cream", jamb=_JAMB, chairs=(_TEAL,), stalls=((0.13, 0.16, 0.20),), curtain=(0.10, 0.15, 0.24), fronts=(0.58, 0.57, 0.52))),
        "靜齋": dict(_PALE, wall=_CREAM, door="louvre", jamb=_JAMB, panes=True, chairs=(_TEAL,), stalls=((0.40, 0.36, 0.42), _PINK), curtain=(0.52, 0.51, 0.46), fronts=(0.32, 0.07, 0.04)),
        "善齋": dict(_WARM, door="cream", jamb=_JAMB, chairs=(_MESH,), stalls=(_PINK, (0.22, 0.28, 0.46)), curtain=(0.40, 0.31, 0.19), fronts=(0.58, 0.57, 0.52), floor="lino"),
        "碩齋": dict(_WARM, door="cream", jamb=_JAMB, steps=True, chairs=(_TEAL, _BLUE), stalls=(_SKY,), curtain=(0.24, 0.25, 0.25), fronts=(0.22, 0.02, 0.02)),
        "儒齋": dict(_WARM, door="cherry", steps=True, chairs=(_TEAL,), stalls=((0.60, 0.27, 0.04),), curtain=(0.50, 0.42, 0.30), fronts=(0.60, 0.58, 0.53)),
        "文齋": dict(_WARM, wall=_CREAM, floor="lino", wet="grey_tiles", grain=(0.28, 0.19, 0.13), door="cream", jamb=_JAMB, panes=True, meter="corridor", cram="walls", runs=("old_pipes",), steps=True, chairs=(_TEAL,), stalls=((0.36, 0.38, 0.40),), curtain=(0.16, 0.13, 0.13), fronts=(0.38, 0.26, 0.20)),
        "慧齋": dict(_PALE, wall=_CREAM, door="louvre", panes=True, meter="dorm", steps=True, chairs=(_TEAL, _TEAL, _BLUE), stalls=((0.60, 0.30, 0.25), (0.48, 0.44, 0.40)), curtain=(0.30, 0.29, 0.29), fronts=(0.42, 0.42, 0.42)),
        "鴻齋": dict(_WARM, wall=_CREAM, door="cream", jamb=_JAMB, panes=True, meter="dorm", runs=("cable_tray",), steps=True, chairs=(_TEAL, _BLUE), stalls=((0.10, 0.18, 0.42),), curtain=(0.09, 0.15, 0.25), fronts=(0.30, 0.20, 0.13)),
        "義齋": dict(_WARM, wall=_CREAM, door="blue", meter="dorm", cram="walls", runs=("old_pipes",), chairs=(_SMOKE, _SMOKE, _TEAL), stalls=((0.16, 0.25, 0.48),), curtain=(0.09, 0.16, 0.26), fronts=(0.14, 0.07, 0.05)),
        "實齋": dict(_PALE, grain=(0.27, 0.23, 0.20), door="louvre", meter="dorm", runs=("old_pipes",), chairs=(_TEAL, _BLUE), stalls=(_PINK,), curtain=(0.12, 0.16, 0.26), fronts=(0.33, 0.34, 0.18)),
        "禮齋": dict(_WARM, wet="grey_tiles", door="blue", meter="corridor", cram="walls", runs=("old_pipes",), steps=True, chairs=(_BLUE, _TEAL), stalls=((0.14, 0.24, 0.42), (0.24, 0.26, 0.27)), curtain=(0.25, 0.31, 0.39), fronts=(0.17, 0.17, 0.19)),
        "華齋": dict(_WARM, door="cream", chairs=(_TEAL, _BLUE), stalls=((0.06, 0.19, 0.50),), curtain=(0.20, 0.29, 0.42), fronts=(0.30, 0.29, 0.28)),
        "信齋": dict(_WARM, wall=_CREAM, door="blue", panes=True, meter="dorm", cram="walls", runs=("old_pipes",), steps=True, chairs=(_BLUE, _TEAL), stalls=((0.05, 0.24, 0.50),), curtain=(0.30, 0.33, 0.30), fronts=(0.32, 0.03, 0.04)),
        "學齋": dict(_WARM, door="cherry", steps=True, chairs=(_TEAL,), stalls=((0.66, 0.33, 0.05),), curtain=(0.46, 0.42, 0.34), fronts=(0.58, 0.58, 0.56))}


def _seen(name: str) -> tuple[dict, dict]:
    """The style and the looks of a dormitory: plain walls down to a dark skirting, bare ceilings, one floor through all dry rooms."""
    own = dict(SEEN[name.rstrip("ABC")])
    wall, floor, wet, ceiling = own.pop("wall", (0.615, 0.605, 0.57)), own.pop("floor", "terrazzo"), own.pop("wet", "tiles"), own.pop("corridor", "paint")
    dry = dict(paint=wall, floor=floor, ceiling="paint", band=False, plain=True)
    return dict(own, seat=own["chairs"][0][1], wash="trough"), {"dorm": dry, "study": dry, "corridor": dict(dry, ceiling=ceiling), "stairs": dict(paint=wall, band=False), "dining": dict(paint=wall), "laundry": dict(paint=wall), "shower": dict(floor=wet), "toilet": dict(floor=wet)}


CENTRES = {"義齋": "宿舍一區服務中心", "禮齋": "宿舍二區服務中心", "雅齋": "宿舍三區服務中心"}


def _dormitory(k: int, name: str) -> tuple[str, dict]:
    """Bedrooms after the list, or every storey with one room that its neighbours do not have where nothing is listed."""
    names = {"dining": "公共廚房", "music": "琴房", "tabletennis": "桌球室", "fitness": "健身室", "club": "齋委會", "study": "齋K", "lounge": "交誼廳", "bath": "共用衛浴", (1, "admin"): CENTRES.get(name, "")}
    style, looks = _seen(name)
    if name not in LISTED:
        own = ("dining", "fitness", "lounge", "music", "study", "tabletennis", "club", "lounge")
        rows = [f"shower dorm*8 {own[(k + 3 * s) % 8]} dorm*8 laundry dorm*8 {own[(k + 3 * s + 2) % 8]} shower dorm*9" for s in range(1, 12)]
        return "dormitory", dict(floors=_storeys(f"lounge dorm*4 {own[k % 8]} laundry study shower dorm*8 {own[(k + 5) % 8]} dorm*8", *rows), names=names | {"study": "自習室"}, style=dict(style, beds="loft"), looks=looks)
    beds, wide, shared, lift, lounges, studies, most, single, men = LISTED[name]
    own = ("club", "fitness", "music", "dining", "tabletennis", "commons", "music", "study")
    rows = [f"{'admin ' if s == 1 and name in CENTRES else ''}{'lounge ' if s in lounges else ''}{'study ' if s in studies else ''}{'' if shared else 'shower '}{'laundry ' if s % 2 else ''}dorm*{most} " + " ".join(own[(k + s + j) % 8] for j in range(8)) for s in ALL]
    return "dormitory", dict(floors=_storeys(*rows), names=names, ordered=True, shared=shared, lift=lift, men=men, lavatory=3.3, style=dict(style, beds="loft", each=beds, single=single), looks=looks, sizes=dict(dorm=(wide - 0.5, wide + 0.12, wide + 0.9, 3.4)))


BARE = {"corridor": dict(ceiling="concrete")}  # pipes and cables show
WARM = {"corridor": dict(floor="tiles_warm")}
PLAIN = {"corridor": dict(floor="vinyl", ceiling="grid")}

# name: kind, or kind and what is special about it
USES: dict[str, str | tuple[str, dict]] = {
    **{name: _dormitory(k, name) for k, name in enumerate(DORMITORIES)},
    "第一綜合大樓: 行政大樓": ("offices", dict(floors=_storeys("admin*3 lounge meeting", "admin*3 office*2 meeting", "office*3 admin*2 meeting*2"), names={(1, "admin"): "教務處", (2, "admin"): "總務處", (3, "admin"): "秘書處"})),
    "第二綜合大樓": ("teaching", dict(floors=_storeys("admin computer*2 study lounge", "computer*3 classroom*2", "classroom*4 seminar", "classroom*2 lecture art", "music*3 classroom*2 office*2", "office*5 seminar graduate", "office*4 graduate*2 meeting", "lounge office*4 seminar"), names={(1, "admin"): "計算機與通訊中心", (1, "study"): "自習室"})),
    "第三綜合大樓": ("teaching", dict(looks=PLAIN, floors=_storeys("lecture classroom*2 admin", "classroom*4 lounge", "classroom*3 computer seminar", "study office*4 seminar", "office*6 graduate", "seminar*2 office*4 lounge", "graduate*2 office*4 meeting", "office*5 computer", "office*4 meeting lounge"), names={(4, "study"): "數學系圖書室"})),
    "第四綜合大樓": ("teaching", dict(floors=_storeys("lecture*2 classroom*2 lounge", "classroom*3 seminar*2 computer"))),
    "創新育成中心": ("incubator", dict(fields=("electronics", "robotics"))), "國立清華大學創新育成中心": ("incubator", dict(fields=("robotics", "code", "bio"), floors=_storeys("cafe admin*2 meeting lounge", "admin*2 lab*2 meeting", "lab*2 admin lounge", "admin*3 workshop meeting", "lab*3 graduate", "admin*2 meeting*2 lounge"), names={"admin": "進駐公司", (1, "admin"): "創新育成中心"})),
    "科儀中心": ("science", dict(fields=("materials", "chem"), floors=_storeys("admin lab*3 meeting", "lab*3 office*2 storage", "cleanlab lab*2 office*2 seminar"))),
    "工程一館": ("engineering", dict(looks=BARE, fields=("robotics", "robotics", "materials"), floors=_storeys("workshop*2 admin classroom lab*2", "classroom*3 lecture office*2", "lab*2 graduate office*4", "computer lab graduate office*4 meeting", "lab*3 storage office*3", "seminar*2 office*5 lounge", "graduate*2 lab office*3", "office*5 meeting", "lab*2 office*4", "office*4 lounge"), names={(1, "admin"): "動力機械工程學系", (1, "workshop"): "實習工廠"})),
    "工程三館": ("engineering", dict(fields=("electronics", "optics"), floors=_storeys("admin lab*2 classroom*2 lounge", "classroom*3 lecture", "lab*3 office*3 graduate", "lab*2 cleanlab office*4", "graduate*2 office*5 meeting", "office*6 lounge seminar*2", "lab*2 office*4 study", "office*5 meeting graduate"), names={(7, "study"): "系圖書室"})),
    "材料科技館: 工程四館": ("engineering", dict(looks=BARE, fields=("materials",), floors=_storeys("workshop lab*3 storage admin", "classroom*2 lab*2 office*3", "lab*3 graduate office*3", "office*5 seminar lab graduate lounge"), names={(1, "admin"): "材料科學工程學系"})),
    "材料實驗館": ("engineering", dict(looks=BARE, fields=("materials", "materials", "physics"), floors=_storeys("lab*3 workshop", "lab*3 storage graduate", "cleanlab*2 lab", "lab*2 office*3 graduate", "lab office*3 lounge"))),
    "合金實驗館": "halls",
    "動機化學實驗室": ("chemistry", dict(looks=BARE, fields=("chem", "robotics"), floors=_storeys("workshop wetlab*2 storage", "wetlab*3 office*2 graduate", "lab*2 office*3 seminar", "wetlab*2 office*3 lounge"))),
    "化學館": ("chemistry", dict(fields=("chem",), floors=_storeys("admin lecture classroom*2 lounge", "wetlab*4 storage", "wetlab*2 office*3 graduate", "classroom*2 wetlab*2 office*2", "wetlab*3 office*2 storage", "wetlab*2 office*4 meeting", "wetlab*2 graduate office*3", "study office*4 seminar"), names={(2, "wetlab"): "普通化學實驗室", (1, "admin"): "化學系辦公室", (8, "study"): "化學系圖書室"})),
    "化工館": ("chemistry", dict(looks=BARE, fields=("chem", "materials"), floors=_storeys("admin plant wetlab classroom", "classroom*3 lecture", "wetlab*2 computer office*3", "wetlab*3 graduate storage", "office*5 wetlab meeting", "wetlab*2 office*3 lounge", "graduate*2 office*4 seminar"), names={(1, "plant"): "單元操作實驗工場"})),
    "物理館": ("science", dict(looks=BARE, fields=("physics", "optics"), floors=_storeys("lecture admin classroom*2 lab*3 workshop", "lab*4 classroom*2 office*3", "lab*2 office*5 graduate lounge", "study office*5 lab*2 seminar", "lab*3 office*4 graduate*2", "cleanlab lab*2 office*4 lounge", "lab*2 storage"), names={(4, "study"): "物理系圖書室", (1, "workshop"): "物理系金工廠", (7, "lab"): "天文觀測室"})),
    "工科館": ("engineering", dict(fields=("physics", "materials", "electronics"), floors=_storeys("admin workshop lab classroom*2", "classroom*3 computer lab", "lab*3 office*4 graduate", "office*6 seminar*2 lounge"))),
    "醫輔中心": ("clinic", dict(floors=_storeys("clinic*3 lounge admin", "clinic*2 office*3 meeting"), names={(2, "clinic"): "諮商室"})),
    "加速器館": ("science", dict(looks=BARE, fields=("physics",), rooms=[dict(level=1, kind="beam_hall", tall=2, ring=[(-262.5, -216.5), (-233.5, -216.5), (-233.5, -201.6), (-262.5, -201.6)])],
        floors=_storeys("admin lab*2 control workshop classroom storage", "lab*2 graduate office*4 seminar"), names={(1, "admin"): "加速器實驗室辦公室", "control": ("數據擷取室", "靶材準備室")})), "高能光電實驗室": ("science", dict(looks=BARE, fields=("optics",))), "同位素館": ("science", dict(fields=("physics", "chem", "bio"))),
    "原子爐": ("science", dict(fields=("physics", "materials"), looks=BARE, rooms=[dict(level=1, kind="reactor", tall=4, ring=[(-257.5, -88), (-234, -88), (-234, -56), (-257.5, -56)])],
        floors=_storeys("control admin*2 lab*3 classroom workshop storage", "office*4 lab graduate meeting office*3"), names={(1, "admin"): "原科中心反應器組", (1, "classroom"): "運轉訓練教室", "control": ("反應器控制室", "輻射監測室", "冷卻水控制室", "數據擷取室")})),
    "生物科技館": ("chemistry", dict(fields=("bio", "chem"), floors=_storeys("admin lecture wetlab lounge", "wetlab*3 storage office*2", "classroom*2 wetlab*2", "wetlab*2 graduate office*3", "wetlab*3 office*2", "office*4 seminar lounge"))),
    "生醫工程與環境科學館": ("chemistry", dict(fields=("bio", "chem", "physics"), floors=_storeys("admin classroom*2 wetlab*2", "wetlab*3 office*3", "lab*2 wetlab graduate office*3", "office*5 seminar computer lounge", "clinic wetlab*2 lab office*2", "wetlab*2 graduate*2 storage", "lab*2 office*4 meeting", "study office*4 wetlab seminar"))),
    "生命科學一館": ("chemistry", dict(fields=("bio",), floors=_storeys("lecture admin lounge", "classroom*2 wetlab", "wetlab*2 office*2", "wetlab*2 storage graduate", "office*4 wetlab", "wetlab*2 office*2", "study office*3 meeting"), names={(1, "lecture"): "生科院演講廳"})),
    "生命科學二館": ("chemistry", dict(fields=("bio", "bio", "chem"), floors=_storeys("admin wetlab*2 classroom lounge", "wetlab*3 office*3", "wetlab*2 graduate office*3 storage", "wetlab*3 office*2", "office*4 wetlab*2 seminar", "wetlab*2 office*4 lounge"))),
    "綠色低碳能源大樓": ("cleanroom", dict(fields=("materials", "optics"))),
    "清華實驗室": ("chemistry", dict(looks=PLAIN, fields=("chem", "optics", "materials"), floors=_storeys("cafe lecture admin lounge", "wetlab*3 lab office*2", "lab*3 graduate office*2", "wetlab*2 cleanlab office*3", "lab*2 wetlab lounge", "wetlab*3 graduate storage", "lab*3 office*3", "office*4 seminar*2 lounge"))),
    "台達館": ("computing", dict(looks=PLAIN, fields=("electronics", "code", "optics"), floors=_storeys("cafe lecture classroom*2 admin", "classroom*3 computer seminar", "lab*2 computer lounge", "lab*2 graduate office*3", "graduate*2 lab office*4", "lab cleanlab*2 office*2", "office*6 meeting", "graduate*3 lab", "office*5 lounge seminar"))),
    "劉炯朗館": ("computing", dict(looks=PLAIN, fields=("code", "code", "electronics"), floors=_storeys("computer*2 classroom admin lounge", "classroom*2 computer lecture", "lab*2 graduate office*3", "graduate*2 lab office*4", "lab*2 seminar office*4", "office*6 lounge", "graduate*3 meeting office*2", "office*4 seminar lab", "lounge office*3 meeting*2 graduate"), names={(1, "admin"): "資訊工程學系"})),
    "教育館": ("teaching", dict(floors=_storeys("lecture classroom*3 admin office*3 lounge", "classroom*4 computer", "art classroom*3 music office*3 seminar"))),
    "人文社會館": ("teaching", dict(looks=WARM, fields=("people",), floors=_storeys("admin classroom*4 lecture lounge cafe", "classroom*3 seminar*2 office*4", "study lab office*6 seminar", "office*7 meeting graduate", "lab*2 office*5 seminar", "office*6 lounge graduate"), names={(3, "study"): "人社分館閱覽室"})),
    "台積館": ("teaching", dict(looks={"corridor": dict(floor="stone", ceiling="grid")}, floors=_storeys("lecture*2 cafe admin", "classroom*3 seminar*4", "computer seminar*3 office*4", "study office*5 meeting", "office*7 lounge", "graduate*2 office*4 seminar", "office*6 meeting", "office*5 lounge", "meeting*2 office*4"), names={(2, "classroom"): "個案討論教室", (1, "lecture"): "孫運璿演講廳"})),
    "竹師教育學院大樓": ("teaching", dict(looks=PLAIN, fields=("people",), floors=_storeys("lounge admin classroom*3 art office*4 cafe seminar", "music*7 dance classroom office*2", "art*2 classroom*3", "classroom*3 computer seminar*2", "lab*3 office*4", "office*6 graduate meeting", "seminar*2 office*5", "office*5 lounge lab"))),
    "總圖書館": ("library", _library()), "社團辦公室": "clubs", "蒙民偉樓": "clubs", "駐衛警察隊": "guard", "電工房": "plant", "藝術工坊": "arts", "陶藝教室": ("arts", dict(alone=400.0, least=99.0)), "宏亮美術館": ("museum", dict(shows=("art",), shops=("books", "gifts"), floors=_storeys("shop storage admin art*2 lounge"), names={(1, "admin"): "策展組", (1, "art"): ("創作教室", "版畫工作室"), "storage": "作品庫房", (1, "lounge"): "導覽志工室"})),
    "捷英文物館": ("museum", dict(shows=("relics", "history"), floors=_storeys("storage admin storage meeting"), names={"storage": ("典藏庫房", "修復室"), "admin": "文物館辦公室"})),
    "合勤演藝廳": ("theatre", {"hall": "recital"}), "大禮堂": ("theatre", {"hall": "assembly"}), "名人堂": ("museum", dict(shows=("history",), shops=("gifts", "books"), floors=_storeys("lounge shop storage", "meeting lounge storage admin"), names={(1, "lounge"): "校園導覽中心", (2, "lounge"): "貴賓室", "admin": "校友服務中心"})), "小吃部": ("canteen", {"open": ["food_street"], "floors": {1: [("kitchen", 2), ("storage", 1)]}}),
    "風雲樓": ("canteen", dict(open=["food_street", "food_street", "pods", "commons"], back="club", floors={1: [("kitchen", 1), ("shop", 3), ("storage", 1)], 2: [("kitchen", 1), ("shop", 4), ("storage", 1)], 3: [("club", 4), ("music", 2), ("meeting", 1)], 4: [("dance", 1), ("club", 3), ("study", 1), ("admin", 1)], 5: [("music", 3), ("club", 3), ("lounge", 1)], 6: [("meeting", 2), ("club", 3), ("exhibition", 1), ("storage", 1)]})),
    "水木生活中心": ("canteen", dict(open=["food_street", "food_street", "coffee"], back="club", zones=[dict(level=1, kind="food_street", share=(0, 0.60, 0, 1)), dict(level=1, kind="books", share=(0.62, 1, 0, 1)),
        dict(level=2, kind="food_street", share=(0, 0.46, 0, 1)), dict(level=2, kind="market", share=(0.48, 0.74, 0, 1)), dict(level=2, kind="gifts", share=(0.76, 1, 0, 1)),
        dict(level=3, kind="coffee", share=(0, 0.42, 0, 1)), dict(level=3, kind="commons", share=(0.44, 0.72, 0, 1)), dict(level=3, kind="pods", share=(0.74, 1, 0, 1))], floors={1: [("shop", 5), ("kitchen", 2), ("storage", 1)], 2: [("shop", 3), ("kitchen", 2), ("admin", 1), ("storage", 1)], 3: [("club", 5), ("music", 2), ("study", 1), ("meeting", 1)]})), "實齋交誼廳": "clubs",
    "清華會館": "guesthouse", "第二招待所": "guesthouse", "莊敬樓": "flats", "自強樓": "flats",
    "桌球館": ("sports", {"hall": "tabletennis"}), "校友體育館": ("sports", {"hall": "badminton"}),
    "新體育館": ("sports", dict(hall="gym", strip=9.0, floors={1: [("admin", 1), ("changing", 2), ("weights_room", 2)], 2: [("dance", 1), ("fitness", 1), ("judo", 1), ("meeting", 1)], 3: [("dance", 1), ("tabletennis", 1), ("office", 3), ("seminar", 1)], 4: [("fitness", 1), ("office", 3), ("lounge", 1), ("storage", 1)], 5: [("office", 4), ("meeting", 1), ("study", 1)]}, names={"dance": "舞蹈教室", "fitness": "體適能教室", "tabletennis": "桌球室"})),
    "游泳池": ("sports", dict(hall="pool", strip=9.0, floors={1: [("admin", 1), ("changing", 4), ("storage", 1)], 2: [("fitness", 1), ("weights_room", 1), ("dance", 1), ("lounge", 1)], 3: [("dance", 1), ("tabletennis", 2), ("meeting", 1), ("office", 2)], 4: [("office", 3), ("lounge", 1), ("fitness", 1), ("storage", 1)]}, names={"dance": "韻律教室"})), "三合院": "house",
}
LABELS = {"第一綜合大樓: 行政大樓": "行政大樓", "材料科技館: 工程四館": "工程四館", "總圖書館": "旺宏館　總圖書館", "新體育館": "體育館", "游泳池": "千紫游泳館", "綠色低碳能源大樓": "李存敏館", "劉炯朗館": "資電館", "國立清華大學創新育成中心": "創新育成大樓", "竹師教育學院大樓": "竹師教育學院"}


HOMES = [(380, 120, 900, 640), (-480, 690, -180, 900)]  # 東院 and 西院, where the teachers live: west, south, east and north in campus metres


def plain(name: str, tags: dict, shape, storeys: int, walls: str) -> tuple[str, str, dict]:
    """The same for a house without a name, guessed from its place, size and walls."""
    if name:
        for word, kind in (("停車", "parking"), ("廢水", "plant"), ("配水", "plant"), ("小吃", "canteen"), ("house", "booth"), ("BTB", "booth")):
            if word in name:
                return name.split(" (")[0], kind, {}
    x, y = shape.centroid.coords[0]
    if tags.get("building") == "dormitory" or any(w < x < e and s < y < n for w, s, e, n in HOMES) and walls != "M":
        return "教職員宿舍", "flats" if storeys > 2 or shape.area > 330 else "house", {}
    if walls != "R" or shape.area < 45:
        return name or ("倉庫" if shape.area > 25 else "工具間"), "shed", {}
    title = name or ("辦公室" if shape.area < 400 else "研究室")
    return title, "offices" if shape.area < 400 else "science", {"directory": title}


def use(name: str, tags: dict) -> tuple[str, str, dict]:
    """Name for the player, kind and wishes for the plan of a building."""
    found = USES.get(name)
    if found is None:
        kind = "dormitory" if tags.get("building") == "dormitory" else "teaching"
        return name or "教職員宿舍", kind, ({"directory": name} if name and kind == "teaching" else {})
    kind, own = (found, {}) if isinstance(found, str) else found
    title = LABELS.get(name, name)
    if kind not in ("dormitory", "house", "flats", "parking", "shed", "plant", "booth"):
        own = dict(own, directory="人文社會學院" if title == "人文社會館" else title)
    return title, kind, own
