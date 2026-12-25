"""Room programmes for the Guangfu campus. The small rooms and their occupants' belongings are imagined."""

from __future__ import annotations

from itertools import groupby
from zlib import crc32


def _floors(*rows: str) -> dict:
    """One line per floor, repeated along its corridors. Consecutive rooms of a kind form one run."""
    return {i: [(kind, len(list(run))) for kind, run in groupby(row.split())] for i, row in enumerate(rows, 1)}


CIRCUITS = ("基礎電路實驗室", "數位邏輯實驗室", "訊號處理實驗室", "嵌入式系統實驗室", "射頻量測室", "電力電子實驗室", "控制系統實驗室")
CODE = ("程式設計實習室", "人工智慧實驗室", "電腦圖學實驗室", "網路系統實驗室", "資訊安全實驗室", "資料庫實驗室", "作業系統實驗室")
UPPER = ("* graduate office * office office seminar", "graduate graduate * meeting office office office", "seminar * * office graduate office office office",
         "office office * graduate meeting office", "graduate office office seminar * office office", "* office office graduate graduate office meeting",
         "meeting office office * office graduate office", "office graduate seminar office * graduate", "seminar office office meeting graduate office lounge")
BARE = {"corridor": dict(ceiling="concrete")}  # pipes and cables show
PLAIN = {"corridor": dict(floor="vinyl", ceiling="grid")}
WARM = {"corridor": dict(floor="tiles_warm")}
STONE = {"corridor": dict(floor="stone", ceiling="grid")}


def _department(kind: str, subject: str, practical: str, *special: str, **options) -> tuple[str, dict]:
    """The storeys that are known from below, above them smaller groups around the research rooms, in another order in every house.
    A * stands for the laboratory of the subject. Laboratories without a name here get theirs from indoors/themes.py."""
    names = {"admin": subject + "辦公室", "seminar": subject + "研討室", "circuits": CIRCUITS, "code_lab": CODE, **options.pop("names", {})}
    first = crc32(subject.encode())
    rows = [*special, *(UPPER[(first + i) % len(UPPER)] for i in range(11 - len(special)))]
    return kind, dict(floors=_floors(*(row.replace("*", practical) for row in rows)), names=names, **options)


def _residence(name: str, number: int = 0) -> tuple[str, dict]:
    """Dormitories share their bathrooms. Every storey has one room that its neighbours do not have; block A also serves meals to the campus."""
    own = ("study", "fitness", "music", "tabletennis", "dining", "lounge", "club")
    rooms, ground = [], f"commons_dorm admin dorm dorm dorm laundry dorm dorm shower {own[number % 7]}"
    if name == "女二舍A棟":
        # The restaurant point on the map lies south of the entrance in the west arm.
        rooms.append(dict(level=1, kind="dorm_food", ring=[(492, -671), (518, -671), (518, -661.7), (492, -661.7)]))
        ground = "commons_dorm kitchen laundry study admin lounge shower"
    elif name == "學生十三舍":
        ground = "commons_dorm study admin dorm dorm dorm laundry shower lounge"
    floors = _floors(ground)
    for i in range(2, 12):
        before = 2 + (i * 3 + len(name)) % 7
        floors[i] = [("dorm", before), ("shower", 1), ("dorm", 2), (own[(number + 3 * i) % 7], 1), ("dorm", 2), ("laundry", 1), ("dorm", 10 - before)]
    return "dormitory", dict(rooms=rooms, floors=floors, both=False,
                             names={"admin": "舍務室", "study": "夜讀室", "lounge": "樓層交誼廳", "laundry": "洗衣曬衣間", "dining": "公共廚房", "music": "琴房", "fitness": "健身室", "tabletennis": "桌球室", "club": "宿委會"},
                             style=dict(top=(0.42, 0.30, 0.19), seat=(0.10, 0.20, 0.21)))


def _library() -> dict:
    """浩然圖書資訊中心: the use of the storeys after the library's own pages and an account by visitors from another library
    (gallery and service at the entrance, periodicals and a cafe above them, foreign books over the hall for media, Chinese books and
    small rooms for research above those). One comes in from the plaza on the second storey, the lowest looks into the garden.
    The round desk behind the door is known from a photograph. How the furniture stands is made up, and so is the top storey."""
    zone = lambda level, kind, x0, x1, y0, y1, **style: dict(level=level, kind=kind, share=(x0, x1, y0, y1), **({"style": style} if style else {}))
    red, blue = (0.30, 0.035, 0.03), (0.05, 0.10, 0.20)
    names = {(1, "commons"): "24K 自習區　藝文空間", (2, "library_desk"): "流通服務台　浩然廳", (3, "periodicals"): "期刊區　咖啡廳", (4, "media"): "語言自學中心　多媒體區", (5, "stacks"): "西文圖書",
             (6, "stacks"): "西文圖書　期刊合訂本", (7, "stacks"): "中文圖書", (8, "reading"): "天光閱覽區", "carrel": "研究小間", "seminar": "團體討論室", (2, "admin"): ("推廣諮詢組", "館長室"),
             (8, "admin"): ("秘書室", "會計室"), (4, "computer"): "多媒體製作室", (4, "music"): "視聽小間"}
    return dict(
        open={1: "commons", 2: "library_desk", 3: "periodicals", 4: "media", 5: "stacks", 6: "stacks", 7: "stacks", 8: "reading"}, strip=10.8, side=270, back="seminar", names=names, grid=8.4, wash=2,
        style=dict(lamps=True, seat=(0.10, 0.14, 0.20), cloth=(0.12, 0.16, 0.22)), skylights=[dict(level=8, ring=[(384, -443), (400, -443), (400, -411), (384, -411)])],
        looks={1: dict(floor="stone", ceiling="paint"), 2: dict(floor="terrazzo", ceiling="paint"), 3: dict(floor="carpet"), 4: dict(floor="planks"), 5: dict(floor="carpet"), 6: dict(floor="carpet"),
               7: dict(floor="planks", ceiling="slats"), 8: dict(floor="planks")},
        floors={1: [("exhibition", 1), ("meeting", 1), ("storage", 2)], 2: [("meeting", 1), ("admin", 2), ("storage", 1)], 3: [("seminar", 2), ("admin", 1)], 4: [("computer", 1), ("seminar", 2), ("music", 2)],
                5: [("study", 1), ("meeting", 1), ("seminar", 2)], 6: [("seminar", 2), ("study", 1)], 7: [("carrel", 10)], 8: [("admin", 2), ("office", 3), ("meeting", 2)]},
        zones=[zone(1, "night_study", 0.0, 0.30, 0.0, 1.0), zone(1, "display", 0.34, 0.62, 0.30, 1.0), zone(1, "lounge", 0.34, 0.62, 0.0, 0.26, cloth=blue), zone(1, "commons", 0.66, 1.0, 0.0, 1.0, cloth=red),
               zone(2, "rotunda", 0.71, 0.91, 0.69, 1.0), zone(2, "haoran", 0.0, 0.28, 0.35, 1.0), zone(2, "exhibition", 0.32, 0.66, 0.62, 1.0), zone(2, "commons", 0.32, 0.62, 0.0, 0.56, cloth=red), zone(2, "lounge", 0.66, 1.0, 0.0, 0.60, cloth=blue),
               zone(3, "periodicals", 0.0, 0.52, 0.0, 1.0), zone(3, "cafe", 0.56, 1.0, 0.0, 0.48), zone(3, "commons", 0.56, 1.0, 0.54, 1.0, cloth=blue),
               zone(4, "terminals", 0.0, 0.30, 0.0, 1.0), zone(4, "media", 0.34, 0.62, 0.50, 1.0), zone(4, "study", 0.34, 0.62, 0.0, 0.45), zone(4, "pods", 0.66, 1.0, 0.0, 1.0, cloth=red),
               zone(5, "reading", 0.0, 0.15, 0.0, 1.0), zone(5, "stacks", 0.18, 0.44, 0.03, 0.97), zone(5, "atrium", 0.46, 0.60, 0.30, 0.70, cloth=red), zone(5, "stacks", 0.62, 0.84, 0.03, 0.97), zone(5, "reading", 0.87, 1.0, 0.0, 1.0),
               zone(6, "reading", 0.0, 0.52, 0.0, 0.22), zone(6, "stacks", 0.03, 0.44, 0.26, 0.95), zone(6, "commons", 0.47, 0.62, 0.30, 0.90, cloth=blue), zone(6, "stacks", 0.65, 0.97, 0.26, 0.95), zone(6, "reading", 0.55, 1.0, 0.0, 0.22),
               zone(7, "stacks", 0.03, 0.40, 0.30, 0.97), zone(7, "reading", 0.03, 0.97, 0.0, 0.26), zone(7, "display", 0.44, 0.62, 0.34, 0.92), zone(7, "stacks", 0.66, 0.97, 0.30, 0.97)])


DORMITORIES = ("研三舍", "研二舍", "研一舍", "學十二舍", "學生十三舍", "女二舍A棟", "女二舍B棟",
               "學生七舍", "學生八舍", "學生九舍", "學生十舍", "學生十一舍", "竹軒宿舍")

# Names are map keys. Each row starts at the first suitable piece of corridor.
USES = {
    **{name: _residence(name, k) for k, name in enumerate(DORMITORIES)},
    "工程一館": _department("engineering", "工學院", "lab", "workshop classroom admin lab", "classroom classroom seminar lab lounge", fields=("robotics", "physics"), looks=BARE, names={"workshop": "實習工場"}),
    "工程二館": _department("engineering", "土木工程學系", "lab", "workshop admin lab classroom", "classroom lab classroom graduate computer", fields=("materials", "physics"), looks=BARE, names={"workshop": "材料試驗室", "computer": "測量與製圖教室"}),
    "工程三館": _department("computing", "資訊工程學系", "code_lab",
                         "code_lab classroom admin lounge seminar", "code_lab circuits graduate office code_lab classroom",
                         "graduate code_lab office office meeting graduate", "circuits graduate seminar office office code_lab", looks=PLAIN),
    "工程四館": _department("engineering", "電機工程學系", "circuits",
                         "circuits lecture admin classroom", "circuits circuits classroom classroom office office",
                         "code_lab office circuits graduate meeting", "graduate circuits office office lab", fields=("electronics", "optics"), names={(1, "lecture"): "國際會議廳"}),
    "工程五館": _department("engineering", "機械工程學系", "lab", "workshop lab classroom admin lounge", "classroom classroom workshop lab seminar", "circuits graduate office office lab", "admin meeting office office classroom",
                         fields=("robotics", "materials", "electronics"), looks=BARE, names={"workshop": "機械實習工場", (4, "admin"): "機械工程學系辦公室", (1, "admin"): "電控工程研究所"}),
    "工程六館": _department("engineering", "材料科學與工程學系", "lab", "lab cleanlab admin classroom", "lab wetlab graduate meeting classroom", "admin seminar lab wetlab office", fields=("materials", "materials", "chem"), looks=PLAIN),
    "電子資訊大樓": _department("computing", "電子資訊研究中心", "circuits",
                          "code_lab admin circuits seminar lounge", "circuits code_lab graduate meeting",
                          "graduate office circuits lab seminar", "code_lab graduate office office circuits", fields=("electronics", "code"), looks=STONE),
    "奈米電子研究大樓": _department("cleanroom", "奈米元件", "circuits",
                              "wafer_lab changing wafer_lab plant meeting", "wafer_lab lab graduate changing wafer_lab",
                              "circuits wafer_lab graduate seminar office", fields=("materials", "optics"), looks=PLAIN, names={"wafer_lab": ("黃光微影室", "薄膜製程室", "乾蝕刻室", "化學清洗室")}),
    "固態電子系統大樓": _department("cleanroom", "固態電子", "circuits", "wafer_lab circuits plant admin", "lab wafer_lab graduate circuits", fields=("materials", "electronics"), looks=PLAIN, names={"wafer_lab": ("無塵室", "擴散爐室", "封裝測試室")}),
    "田家炳光電大樓": _department("science", "光電工程學系", "lab", "lab classroom admin circuits", "lab lab classroom graduate office", fields=("optics",), looks=PLAIN),
    "交映樓": _department("science", "光電", "lab", "lab exhibition admin code_lab", "classroom lab lab graduate", fields=("optics", "optics", "electronics")),
    "資訊技術服務中心": _department("computing", "網路服務", "code_lab", "admin code_lab meeting classroom", "plant code_lab office graduate", names={"plant": "校園網路機房", "code_lab": ("PC 教室", "多媒體教室", "遠距教學教室")}),
    "土木結構實驗室": ("halls", dict(strip=10.2, fields=("materials", "physics"), names={"hallroom": "結構試驗大廳", (1, "lab"): "應力量測室"},
                              floors=_floors("workshop lab admin", "lab graduate office", "seminar office graduate", "graduate lab office", "office office meeting", "plant office storage"))),
    "防災工程研究中心": _department("engineering", "防災", "lab", "lab seminar admin", fields=("physics", "code"), names={"lab": ("水工試驗室", "地震監測室", "邊坡監測室")}),
    "環境工程研究所": _department("chemistry", "環境工程研究所", "wetlab", "wetlab lab admin classroom", fields=("chem", "bio")),
    "科學一館": _department("teaching", "應用數學系", "computer", "chalk_hall classroom admin chalk_hall seminar", "chalk_hall classroom computer office study", "classroom classroom study office office seminar",
                         looks=WARM, names={"computer": "數值分析教室", "chalk_hall": "微積分階梯教室", "study": "數學圖書室"}),
    "科學二館": _department("chemistry", "應用化學系", "wetlab", "chalk_hall wetlab classroom admin", "wetlab wetlab chalk_hall graduate office",
                         fields=("chem",), names={"chalk_hall": "普通化學階梯教室"}),
    "科學三館": _department("science", "電子物理系", "lab", "chalk_hall lab classroom admin", "lab chalk_hall graduate classroom lab",
                         fields=("physics", "optics"), looks=BARE, names={"chalk_hall": "普通物理階梯教室"}),
    "綜合一館": _department("teaching", "通識教育中心", "computer", "classroom chalk_hall admin classroom lounge", "classroom chalk_hall classroom classroom lounge", "classroom classroom computer classroom lounge", "classroom classroom seminar classroom lounge",
                         looks=WARM, names={"computer": "多媒體教室", "chalk_hall": "階梯教室"}),
    "管理一館": _department("teaching", "管理科學系", "computer", "lecture classroom admin lounge", "classroom seminar classroom computer", looks=STONE, names={"computer": "管理資訊教室", (1, "admin"): "管理學院辦公室"}),
    "管理二館": _department("teaching", "資訊管理與財務金融學系", "computer", "seminar lecture admin lounge", "classroom classroom seminar computer", looks=STONE, names={"computer": "決策模擬教室", (1, "seminar"): "個案討論教室"}),
    "人社一館": _department("teaching", "外國語文學系", "study", "exhibition seminar classroom admin", "media classroom classroom seminar", "seminar seminar classroom media", names={"study": "人文資料室", "media": "語言視聽教室", (3, "seminar"): "翻轉教室"}),
    "人社二舘": _department("teaching", "教育研究所", "media", "classroom admin media lounge", "classroom seminar art classroom", names={"media": "微型教學教室", "art": "視覺藝術教室"}),
    "人社三館": _department("teaching", "應用藝術研究所", "art", "art exhibition admin lounge", "art art media classroom", "classroom media graduate office", "graduate art office office", "music music office office classroom", "music music music office classroom",
                         names={"art": ("設計工作室", "攝影棚", "模型製作室", "動畫工作室"), (5, "music"): "聲音工作室", (6, "music"): ("雙鋼琴教室", "琴房", "琴房", "錄音室")}),
    "浩然圖書資訊中心": ("library", _library()),
    "行政大樓": ("offices", dict(floors=_floors("admin admin meeting lounge", "meeting office office admin"),
                             names={(1, "admin"): "聯合服務中心", (2, "meeting"): "校務會議室"})),
    "服務大樓": ("offices", dict(floors=_floors("admin lounge meeting", "meeting admin office", "office admin office", "admin office meeting", "meeting office office"))),
    # The hall rises through both storeys around it, its stage is at the north end, foyers lie on the east and south.
    "中正堂": ("clubs", dict(back="meeting", rooms=[dict(level=1, kind="concert", tall=4, ring=[(401.5, -255.5), (428.5, -255.5), (428.5, -213.5), (401.5, -213.5)])],
                           style=dict(seat=(0.31, 0.032, 0.033)),
                           floors=_floors("lounge admin changing storage meeting", "exhibition changing music admin storage"),
                           names={(1, "lounge"): "前廳休息區", (1, "admin"): "場地服務處", (1, "meeting"): "貴賓室", (2, "admin"): "藝文中心辦公室", "changing": "演員化妝間", "exhibition": "藝文走廊"})),
    "學生活動中心": ("clubs", dict(
        rooms=[dict(level=2, tall=2, kind="studio_stage", ring=[(563, -445), (592, -445), (592, -425), (563, -425)])],
        floors=_floors("club_hall admin club club dance meeting", "music club meeting music club", "club music music lounge meeting",
                       "dance club club meeting art", "art club seminar club club", "music club club lounge dance"),
        names={"admin": "課外活動組", (1, "club"): "學生會", (2, "club"): "劇場工作室", (3, "club"): "合唱團社辦",
               (4, "club"): "熱舞社社辦", (5, "club"): "攝影社社辦", (6, "club"): "吉他社社辦", "music": "練團室"})),
    "交誼廳與自習室": ("clubs", dict(floors=_floors("commons_dorm lounge", "study seminar"), names={"study": "通宵自習室"})),
    "第二餐廳": ("canteen", dict(strip=8.2, open=("food_street", "food_hall", "commons"), grid=7.6,
                            back="commons", shops=("books", "gifts"), floors=_floors("cafe shop kitchen shop storage", "commons kitchen cafe storage", "commons club study club music lounge"),
                            names={(1, "food_street"): "二餐美食街", (2, "food_hall"): "自助餐廳", (1, "commons"): "用餐與自習區", "commons": "課後共學區"},
                            looks={1: dict(floor="tiles"), 2: dict(floor="tiles_warm"), 3: dict(floor="planks", ceiling="slats")},
                            style=dict(top=(0.50, 0.44, 0.32), seat=(0.25, 0.08, 0.04)))),
    "小木屋鬆餅": ("booth", dict(alone=280.0, single_room="cafe")),
    "體育館": ("sports", dict(hall="gym", strip=9.0, floors=_floors("changing admin weights_room changing storage", "fitness dance judo", "dance tabletennis storage"),
                         names={"fitness": "健身中心", "gym": "籃排球場"}, style=dict(seat=(0.09, 0.19, 0.31)))),
    "綜合球館": ("sports", dict(hall="practice", strip=9.0, floors=_floors("changing admin storage", "tabletennis fitness", "tabletennis storage"),
                          looks={"practice": dict(floor="court")})),
    "羽球館": ("sports", dict(hall="badminton", strip=7.5, floors=_floors("changing storage", "admin lounge", "fitness storage"))),
    "游泳館": ("sports", dict(hall="pool", strip=11.0, side=270, floors=_floors("changing shower changing admin", "fitness lounge storage", "plant storage"),
                         names={"pool": "室內溫水游泳池", "admin": "泳池服務處"})),
    "第三招待所": ("guesthouse", dict(floors=_floors("admin lounge guest guest", "guest guest guest laundry", "guest guest lounge guest", "guest meeting guest guest"))),
    "水質淨化廠": ("plant", dict(floors=_floors("plant plant wetlab", "admin plant storage"), names={"wetlab": "水質檢驗室"})),
    "北大門": ("guard", {}), "南大門": ("guard", {}),
}

LABELS = {"人社二舘": "人社二館", "小木屋鬆餅": "鬆餅小屋"}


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
    if 320 < x < 420 and -110 < y < 0 and storeys > 4:  # towers of flats beside the campus
        return name or "集合住宅", "flats", dict(lift=True)
    if 320 < x < 420 and -110 < y < 0:
        return name or "宿舍服務站", "clubs", dict(ground=_floors("commons_dorm laundry study")[1])
    if y < -690 or 440 < x < 540 and -675 < y < -560:
        return name or "宿舍附樓", "clubs", dict(floors=_floors("laundry lounge", "study club", "club study", "study lounge", "meeting club"))
    if x > 590 or 80 < x < 180 and y < -350:
        return name or "實驗附樓", "engineering", dict(floors=_floors("workshop lab storage", "circuits graduate office"))
    return name or "校務辦公室", "offices", dict(floors=_floors("admin lounge office", "meeting office", "office admin", "admin meeting"))
