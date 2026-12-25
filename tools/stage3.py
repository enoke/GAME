"""Plan the seven contact sheets using the installed scene indexes."""
import json
import math
import sys
from pathlib import Path

SCENES = Path("data/scenes")
CAMPUS = "清華大學與交通大學"
OTHER = ["合歡山", "玉山", "日月潭", "富士山", "河口湖_大石公園", "skogafoss",
         "66.5_100.5", "colosseum", "moscow_kremlin", "東京鐵塔"]
ROOMS = [
    "library,13c40dcc,1,-4.8,-16.4,1.6,17,4,11,0",
    "gym,f2280a96,1,-15.5,13.6,1.6,95,-6,11,0",
    "dorm,56edf8c9,2,-12,-0.1,1.6,0,-5,11,0",
    "haoran,c9ee24dd,2,8.67,12.33,1.5,-116.9,-4,11,0",
    "science,1340c910,1,22,-5.6,1.6,-150,-6,11,0",
    "engineering,4a1c690b,1,-8.3,-9.4,1.6,90,-6,11,1",
]


def read(path):
    return path.read_text(encoding="utf-8-sig").strip()


def cameras(path):
    return {v.split(",")[0]: v for v in read(path).split(";") if v}


def viewpoint(name, point):
    x, z = point["x"], -point["y"]
    angle = math.radians(point["heading"])
    return f"{name},{x},1.65,{z},{x+12*math.sin(angle):.2f},2.3,{z-12*math.cos(angle):.2f},10,0,5,57"


def plan(scratch):
    local = cameras(scratch / "round3/logs/cams/cams.txt")
    region = cameras(scratch / "onemap/cams_region.txt")
    places = {p["name"]: p for p in json.loads(read(SCENES / "新竹/scene.json"))["places"]}
    keys = {h["key"] for file in (SCENES / CAMPUS / "indoors").glob("*/index.json")
            for h in json.loads(read(file))}
    for room in ROOMS:
        if room.split(",")[1] not in keys:
            raise ValueError(f"Missing house for {room}")
    yield "nthu", "新竹", "look", [region[k] for k in "n01_gate n02_lib n02b_lib n04_eng1 n06_hss n10_chem".split()]
    yield "nycu", "新竹", "look", [region[k] for k in "c06_eic c07_sse c10_eng6 c16_hum2".split()]
    yield "nycu", CAMPUS, "look", [local[k] for k in ("c12_gate", "h06_haoran")]
    yield "rooms", CAMPUS, "inside", ROOMS
    trail = read(scratch / "round4/logs/a2.txt").removeprefix("--trail=")
    points = [tuple(map(float, item.split(","))) for item in trail.split(";") if item]
    views = []
    for i in (20, 55, 70, 80, 90, 100):
        x, z = points[i]
        u, v = points[i+1]
        views.append(f"path{i},{x},1.65,{z},{u},1.65,{v},10,0,5,61")
    yield "path", "新竹", "look", views
    for group, names in [
        ("city", ["新竹火車站", "新竹東門城（迎曦門）", "護城河親水公園", "新竹都城隍廟", "新竹孔廟", "南寮漁港"]),
        ("county", ["竹東車站", "竹東中央市場", "北埔老街", "內灣老街與內灣車站", "司馬庫斯部落", "大霸尖山"]),
    ]:
        yield group, "新竹", "look", [viewpoint(group + str(i), places[n]) for i, n in enumerate(names)]
    for i, scene in enumerate(OTHER):
        spawn = json.loads(read(SCENES / scene / "scene.json"))["spawn"]
        yield "other", scene, "look", [viewpoint(f"spot{i}", spawn)]


def main():
    scratch = Path(sys.argv[1])
    tasks, sheets = [], {}
    for group, scene, task, views in plan(scratch):
        sheets.setdefault(group, []).extend(v.split(",")[0] for v in views)
        tasks.append("\t".join((scene, task, ";".join(views))))
    names = [name for sheet in sheets.values() for name in sheet]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate photo names")
    print(f"{len(tasks)} jobs, {len(names)} photos, {len(sheets)} sheets")
    if len(sys.argv) == 3:
        out = Path(sys.argv[2])
        for file, rows in [("jobs", tasks), ("sheets", [" ".join([k, *v]) for k, v in sheets.items()])]:
            (out / file).write_bytes(("\n".join(rows) + "\n").encode("utf8"))


if __name__ == "__main__":
    main()
