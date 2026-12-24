"""Room programmes for the Guangfu campus. The small rooms and their occupants' belongings are imagined."""

from __future__ import annotations

from itertools import groupby


def _floors(*rows: str) -> dict:
    """One line per floor, repeated along its corridors. Consecutive rooms of a kind form one run."""
    return {i: [(kind, len(list(run))) for kind, run in groupby(row.split())] for i, row in enumerate(rows, 1)}


def _department(kind: str, subject: str, practical: str, *special: str, **options) -> tuple[str, dict]:
    """Public classrooms below, teaching laboratories, then smaller groups around the research rooms."""
    names = {"admin": subject + "辦公室", "seminar": subject + "研討室", practical: subject + "實驗室", **options.pop("names", {})}
    rows = list(special)
    for i in range(len(rows), 11):
        order = ("classroom admin classroom lounge meeting", "classroom * * seminar office office",
                 "* graduate office * office office seminar", "graduate graduate * meeting office office office",
                 "seminar * * office graduate office office office", "office office * graduate meeting office",
                 "graduate office office seminar * office office", "* office office graduate graduate office meeting",
                 "meeting office office * office graduate office", "office graduate seminar office * graduate",
                 "seminar office office meeting graduate office lounge")[i]
        rows.append(order.replace("*", practical))
    return kind, dict(floors=_floors(*rows), names=names, **options)


def _residence(name: str) -> tuple[str, dict]:
    """Dormitories share their bathrooms. The ground floor of block A also serves meals to the campus."""
    rooms = []
    ground = "commons_dorm admin dorm dorm dorm laundry dorm dorm shower study"
    if name == "女二舍A棟":
        # The restaurant point on the map lies south of the entrance in the west arm.
        rooms.append(dict(level=1, kind="dorm_food", ring=[(492, -671), (518, -671), (518, -661.7), (492, -661.7)]))
        ground = "commons_dorm kitchen laundry study admin lounge shower"
    elif name == "學生十三舍":
        ground = "commons_dorm study admin dorm dorm dorm laundry shower lounge"
    floors = _floors(ground)
    for i in range(2, 12):
        amenity = ("study", "laundry", "lounge", "laundry")[i % 4]
        before = 2 + (i * 3 + len(name)) % 7
        floors[i] = [("dorm", before), ("shower", 1), ("dorm", 4), (amenity, 1), ("dorm", 10 - before)]
    return "dormitory", dict(rooms=rooms, floors=floors, both=False,
                             names={"admin": "舍務室", "study": "夜讀室", "lounge": "樓層交誼廳", "laundry": "洗衣曬衣間"},
                             style=dict(top=(0.42, 0.30, 0.19), seat=(0.10, 0.20, 0.21)))


def _library() -> dict:
    """浩然圖書資訊中心: the use of the storeys after the library's own pages and an account by visitors from another library
    (gallery and service below, periodicals and a cafe above them, foreign books on the 4th and 5th storey, Chinese books and
    small rooms for research on the 6th, the offices of the university on top). How the furniture stands is made up."""
    zone = lambda level, kind, x0, x1, y0, y1, **style: dict(level=level, kind=kind, share=(x0, x1, y0, y1), **({"style": style} if style else {}))
    red, blue = (0.30, 0.035, 0.03), (0.05, 0.10, 0.20)
    names = {(1, "library_desk"): "流通服務台　藝文空間　24K", (2, "periodicals"): "期刊區　咖啡廳", (3, "media"): "語言自學中心　多媒體區", (4, "stacks"): "西文圖書", (5, "stacks"): "西文圖書　期刊合訂本", (6, "stacks"): "中文圖書", "carrel": "研究小間", "seminar": "討論室", (7, "admin"): "行政單位"}
    return dict(
        open=("library_desk", "periodicals", "media", "stacks", "stacks", "stacks", None), strip=10.8, side=270, names=names, grid=8.4, wash=2,
        style=dict(lamps=True, seat=(0.10, 0.14, 0.20), cloth=(0.12, 0.16, 0.22)),
        looks={1: dict(floor="stone", ceiling="paint"), 2: dict(floor="carpet"), 3: dict(floor="planks"), 4: dict(floor="carpet"), 5: dict(floor="carpet"), 6: dict(floor="planks", ceiling="slats")},
        floors={1: [("meeting", 1), ("admin", 2), ("storage", 1)], 2: [("seminar", 2), ("admin", 2)], 3: [("computer", 1), ("seminar", 2), ("music", 2)], 4: [("study", 1), ("meeting", 1), ("seminar", 2)], 5: [("seminar", 2), ("study", 1)], 6: [("carrel", 10)], 7: [("admin", 2), ("meeting", 1), ("office", 4), ("lounge", 1)]},
        zones=[zone(1, "night_study", 0.0, 0.25, 0.0, 1.0), zone(1, "display", 0.29, 0.54, 0.16, 0.77),
               zone(1, "haoran", 0.57, 0.88, 0.43, 0.93), zone(1, "commons", 0.58, 0.83, 0.08, 0.38, cloth=red),
               zone(1, "atrium", 0.87, 1.0, 0.05, 0.97, cloth=blue),
               zone(2, "periodicals", 0.0, 0.52, 0.22, 1.0), zone(2, "cafe", 0.56, 1.0, 0.20, 0.52), zone(2, "commons", 0.56, 1.0, 0.56, 1.0, cloth=blue),
               zone(3, "terminals", 0.0, 0.30, 0.22, 1.0), zone(3, "media", 0.34, 0.62, 0.55, 1.0), zone(3, "study", 0.34, 0.62, 0.20, 0.50), zone(3, "commons", 0.66, 1.0, 0.20, 1.0, cloth=red),
               zone(4, "reading", 0.0, 0.15, 0.0, 1.0), zone(4, "stacks", 0.18, 0.44, 0.03, 0.97), zone(4, "atrium", 0.46, 0.60, 0.30, 0.70, cloth=red), zone(4, "stacks", 0.62, 0.84, 0.03, 0.97), zone(4, "reading", 0.87, 1.0, 0.0, 1.0),
               zone(5, "reading", 0.0, 0.52, 0.78, 1.0), zone(5, "stacks", 0.03, 0.44, 0.05, 0.74), zone(5, "commons", 0.47, 0.62, 0.10, 0.70, cloth=blue), zone(5, "stacks", 0.65, 0.97, 0.05, 0.74), zone(5, "reading", 0.55, 1.0, 0.78, 1.0),
               zone(6, "stacks", 0.03, 0.40, 0.30, 0.97), zone(6, "reading", 0.03, 0.97, 0.0, 0.26), zone(6, "display", 0.44, 0.62, 0.34, 0.92), zone(6, "stacks", 0.66, 0.97, 0.30, 0.97)])


DORMITORIES = ("研三舍", "研二舍", "研一舍", "學十二舍", "學生十三舍", "女二舍A棟", "女二舍B棟",
               "學生七舍", "學生八舍", "學生九舍", "學生十舍", "學生十一舍", "竹軒宿舍")

# Names are map keys. Each row starts at the first suitable piece of corridor.
USES = {
    **{name: _residence(name) for name in DORMITORIES},
    "工程一館": _department("engineering", "機械", "workshop", "workshop classroom admin lab", names={"workshop": "機械實習工場"}),
    "工程二館": _department("engineering", "土木", "lab", "workshop admin lab classroom", names={"lab": "材料力學實驗室"}),
    "工程三館": _department("computing", "資訊工程", "code_lab",
                         "code_lab classroom admin lounge seminar", "code_lab circuits graduate office code_lab classroom",
                         "graduate code_lab office office meeting graduate", "circuits graduate seminar office office code_lab",
                         names={"code_lab": "程式設計實習室", (2, "code_lab"): "作業系統實驗室", (3, "code_lab"): "圖學實驗室"}),
    "工程四館": _department("engineering", "電子工程", "circuits",
                         "circuits code_lab admin classroom", "circuits circuits graduate seminar office office",
                         "code_lab office circuits graduate meeting", "graduate circuits office office lab",
                         names={(1, "circuits"): "基礎電路實驗室", (2, "circuits"): "數位邏輯實驗室", (3, "circuits"): "訊號與系統實驗室"}),
    "工程五館": _department("engineering", "材料", "wetlab", "lab workshop wetlab admin classroom"),
    "工程六館": _department("cleanroom", "微電子", "circuits", "wafer_lab changing admin plant", "circuits lab graduate meeting"),
    "電子資訊大樓": _department("computing", "電信", "circuits",
                          "code_lab admin circuits seminar lounge", "circuits code_lab graduate meeting",
                          "graduate office circuits lab seminar", "code_lab graduate office office circuits",
                          names={"code_lab": "通訊網路實驗室", (2, "circuits"): "射頻量測室", (3, "lab"): "光纖通訊實驗室"}),
    "奈米電子研究大樓": _department("cleanroom", "奈米元件", "circuits",
                              "wafer_lab changing wafer_lab plant meeting", "wafer_lab lab graduate changing wafer_lab",
                              "circuits wafer_lab graduate seminar office", names={(2, "wafer_lab"): "黃光微影室", (3, "wafer_lab"): "薄膜製程室"}),
    "固態電子系統大樓": _department("cleanroom", "固態電子", "circuits", "wafer_lab circuits plant admin", "lab wafer_lab graduate circuits"),
    "田家炳光電大樓": _department("science", "光電", "circuits", "lab classroom admin circuits"),
    "交映樓": _department("science", "影像光學", "lab", "lab exhibition admin code_lab"),
    "資訊技術服務中心": _department("computing", "網路服務", "code_lab", "admin code_lab meeting classroom", "plant code_lab office graduate"),
    "土木結構實驗室": ("halls", dict(strip=10.2, names={"hallroom": "結構試驗大廳", "lab": "應力量測室"},
                              floors=_floors("workshop lab admin", "lab graduate office", "seminar office graduate", "graduate lab office", "office office meeting", "plant office storage"))),
    "防災工程研究中心": _department("engineering", "防災", "lab", "lab seminar admin"),
    "環境工程研究所": _department("chemistry", "環境工程", "wetlab", "wetlab lab admin classroom"),
    "科學一館": _department("teaching", "應用數學", "code_lab", "chalk_hall classroom admin chalk_hall seminar", "chalk_hall classroom code_lab office study",
                         names={"code_lab": "數值分析教室", "chalk_hall": "微積分階梯教室"}),
    "科學二館": _department("chemistry", "應用化學", "wetlab", "chalk_hall wetlab classroom admin", "wetlab wetlab chalk_hall graduate office",
                         names={"chalk_hall": "普通化學階梯教室"}),
    "科學三館": _department("science", "物理", "lab", "chalk_hall lab classroom admin", "lab chalk_hall graduate classroom circuits",
                         names={"chalk_hall": "物理階梯教室", "lab": "近代物理實驗室"}),
    "綜合一館": _department("teaching", "通識教育", "computer", "classroom chalk_hall admin classroom lounge", names={"computer": "多媒體教室"}),
    "管理一館": _department("teaching", "管理科學", "computer", names={"computer": "管理資訊教室"}),
    "管理二館": _department("teaching", "經營管理", "computer", "seminar lecture admin lounge", names={"computer": "決策模擬教室"}),
    "人社一館": _department("teaching", "人文社會", "study", "exhibition seminar classroom admin", names={"study": "人文資料室"}),
    "人社二舘": _department("teaching", "語言", "media", "classroom admin media lounge", names={"media": "語言視聽教室"}),
    "人社三館": _department("teaching", "傳播", "art", "art exhibition admin lounge", names={"art": "設計工作室"}),
    "浩然圖書資訊中心": ("library", _library()),
    "行政大樓": ("offices", dict(floors=_floors("admin admin meeting lounge", "meeting office office admin"),
                             names={(1, "admin"): "聯合服務中心", (2, "meeting"): "校務會議室"})),
    "服務大樓": ("offices", dict(floors=_floors("admin lounge meeting", "meeting admin office", "office admin office", "admin office meeting", "meeting office office"))),
    # The hall lies in the middle with its stage at the north end, foyers on the east and south, the balcony is entered on 3F.
    "中正堂": ("clubs", dict(rooms=[dict(level=1, kind="concert", tall=4, ring=[(394.3, -257.0), (425.4, -257.0), (425.4, -219.2), (394.3, -219.2)], doors={3: 180})],
                           style=dict(seat=(0.31, 0.032, 0.033)),
                           floors=_floors("lounge admin changing storage meeting", "changing meeting storage office music", "exhibition music dance office storage", "admin art seminar office plant"),
                           names={(1, "lounge"): "前廳休息區", (1, "admin"): "場地服務處", (1, "meeting"): "貴賓室", (4, "admin"): "藝文中心辦公室", "changing": "演員化妝間", "meeting": "排練室", (4, "plant"): "燈光音響控制室"})),
    "學生活動中心": ("clubs", dict(
        rooms=[dict(level=2, tall=2, kind="studio_stage", ring=[(563, -445), (592, -445), (592, -425), (563, -425)])],
        floors=_floors("club_hall admin club club dance meeting", "music club meeting music club", "club music music lounge meeting",
                       "dance club club meeting art", "art club seminar club club", "music club club lounge dance"),
        names={"admin": "課外活動組", (1, "club"): "學生會", (2, "club"): "劇場工作室", (3, "club"): "合唱團社辦",
               (4, "club"): "熱舞社社辦", (5, "club"): "攝影社社辦", (6, "club"): "吉他社社辦", "music": "練團室"})),
    "交誼廳與自習室": ("clubs", dict(floors=_floors("commons_dorm lounge", "study seminar"), names={"study": "通宵自習室"})),
    "第二餐廳": ("canteen", dict(strip=8.2, open=("food_hall", "food_hall", "commons"), grid=7.6,
                            floors=_floors("shop kitchen storage", "kitchen cafe storage", "study meeting lounge"),
                            names={(1, "food_hall"): "二餐美食街", (2, "food_hall"): "自助餐廳", "commons": "課後共學區"},
                            looks={1: dict(floor="tiles"), 2: dict(floor="tiles_warm"), 3: dict(floor="planks", ceiling="slats")},
                            style=dict(top=(0.50, 0.44, 0.32), seat=(0.25, 0.08, 0.04)))),
    "24k": ("canteen", dict(open=("food_hall", "cafe", "study"))),
    "小木屋鬆餅": ("booth", dict(alone=280.0, single_room="cafe")),
    "體育館": ("sports", dict(hall="games", strip=9.0, floors=_floors("changing admin changing storage", "fitness dance", "dance fitness storage"),
                         names={"fitness": "健身中心", "games": "籃排球場"}, style=dict(seat=(0.09, 0.19, 0.31)))),
    "綜合球館": ("sports", dict(hall="practice", strip=9.0, floors=_floors("changing admin storage", "tabletennis fitness", "tabletennis storage"),
                          looks={"practice": dict(floor="court")})),
    "羽球館": ("sports", dict(hall="badminton", strip=7.5, floors=_floors("changing storage", "admin lounge", "fitness storage"))),
    "游泳館": ("sports", dict(hall="pool", strip=11.0, side=270, floors=_floors("changing shower changing admin", "fitness lounge storage", "plant storage"),
                         names={"pool": "室內溫水游泳池", "admin": "泳池服務處"})),
    "第三招待所": ("guesthouse", dict(floors=_floors("admin lounge guest guest", "guest guest guest laundry", "guest guest lounge guest", "guest meeting guest guest"))),
    "水質淨化廠": ("plant", dict(floors=_floors("plant plant wetlab", "admin plant storage"), names={"wetlab": "水質檢驗室"})),
    "北大門": ("guard", {}), "南大門": ("guard", {}),
}

LABELS = {"人社二舘": "人社二館", "24k": "24K 餐廳", "小木屋鬆餅": "鬆餅小屋"}


def use(name: str) -> tuple[str, str, dict]:
    """The label for the player, use and wishes for the plan."""
    kind, own = USES.get(name, ("teaching", {}))
    return LABELS.get(name, name), kind, dict(own)


def plain(name: str, tags: dict, shape, storeys: int, walls: str) -> tuple[str, str, dict]:
    """Give the unnamed annexes a use consistent with their neighbours, construction and floor area."""
    if name in USES:
        return use(name)
    area = shape.area
    x, y = shape.centroid.coords[0]
    if tags.get("building") == "dormitory":
        return name or "學生宿舍", *_residence(name)
    if area > 1000 or "停車" in name:
        return name or "機車停車場", "parking", dict(open=("parking", "parking"), floors=_floors("guard storage", "storage plant"))
    if walls != "R" or area < 60 or storeys == 1 and area < 130:
        return name or ("倉庫" if area > 25 else "工具間"), "shed", {}
    if 320 < x < 420 and -110 < y < 0:
        return name or "宿舍服務站", "clubs", dict(ground=_floors("commons_dorm laundry study")[1])
    if y < -690 or 440 < x < 540 and -675 < y < -560:
        return name or "宿舍附樓", "clubs", dict(floors=_floors("laundry lounge", "study club", "club study", "study lounge", "meeting club"))
    if x > 590 or 80 < x < 180 and y < -350:
        return name or "實驗附樓", "engineering", dict(floors=_floors("workshop lab storage", "circuits graduate office"))
    return name or "校務辦公室", "offices", dict(floors=_floors("admin lounge office", "meeting office", "office admin", "admin meeting"))
