"""cams.py [NAME...]: the 22 places of the photographs, checked against houses and trees; writes cams.txt for photo.sh and prints what stands in the way.
name, photograph, label, eye x z height, bearing in degrees (0 north, 90 east), rise of the view, hour, weather, month, field of view."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString
import ground as G
C = [
 ("n01_gate", "chem_00", "化工館與校門", 269, -682.5, 1.6, 241.2, 9.8, 11, 1, 7, 40),
 ("n02_lib", "lib_05", "旺宏館", 10.8, -481.8, 1.6, 342.1, 10.9, 11, 3, 9, 52),
 ("n02b_lib", "lib_01", "旺宏館東側", 150.0, -569.0, 1.6, 269.2, 7.1, 14, 0, 5, 27.7),
 ("n03_eecs", "eecs_03", "資電館", -205, -496, 1.6, 270, 14.0, 10, 2, 9, 60),
 ("n04_eng1", "eng1_01", "工程一館", 85, -545, 1.6, 123, 9.0, 14, 3, 3, 51),
 ("n05_mmw", "mmw_00", "蒙民偉樓", -211.5, -351.5, 1.6, 244, 13.0, 9.7, 1, 8, 67),
 ("n06_hss", "hss_05", "人社院", -447, 77, 1.6, 252.7, 14.6, 11.9, 0, 9, 53),
 ("n07_tsmc", "tsmc_01", "台積館", -598, 500.7, 1.6, 349, 17.0, 15.3, 3, 1, 40),
 ("n08_table", "main_01", "桌球館", -340, -419.5, 1.6, 90, 6.9, 9, 3, 3, 50),
 ("n09_lit", "lit_02", "文學館", -463.4, -7.5, 1.6, 22, 4.0, 15.5, 0, 6, 78),
 ("n10_chem", "chem_01", "化學館", 101, -557, 1.6, 38, 6.5, 16.5, 3, 7, 48),
 ("c01_hum1", "nc_44", "人社一館", 421, 325.4, 1.6, 176, 4.8, 10.7, 3, 11, 78),
 ("c02_itc", "nc_54", "資訊技術服務中心", 353.5, 271.5, 1.6, 221, 2.0, 10.6, 3, 11, 78),
 ("c03_mgmt", "nc_64", "管理一館", 611.6, 347.8, 1.6, 340, 5.0, 11, 3, 11, 78),
 ("c04_hall", "nc_32", "中正堂", 458, 283, 1.6, 310, 5.0, 9, 1, 9, 47),
 ("c06_eic", "nc_69", "電子資訊大樓", 646, 404, 1.6, 107, 4.0, 15.6, 0, 12, 74),
 ("c07_sse", "nc_78", "固態電子系統大樓", 586, 471, 1.6, 82, 2.0, 12, 3, 12, 57),
 ("h13_haoran", "h13", "浩然", 335, 429.5, 2.5, 96.5, 7.1, 14, 3, 1, 84.6),
 ("h06_haoran", "h6", "浩然", 344.7, 434.8, 1.6, 96.7, 9.1, 15, 1, 5, 51.3),
 ("h05_haoran", "h5", "浩然", 334.7, 370.4, 1.6, 154.1, 5.9, 11, 2, 5, 24),
 ("h11_haoran", "h11", "浩然", 542, 355.5, 118, 238, -31.9, 11, 1, 3, 25.6),
 ("c08_eng3", "nc_38", "工程三館", 301, 341.5, 1.6, 215, 2.0, 10, 3, 11, 78),
 ("c09_eng4", "nc_41", "工程四館", 247.3, 335.0, 1.6, 252, 0.0, 10, 3, 11, 78),
 ("c10_eng6", "nc_16", "工程六館", 90, 438, 1.6, 126.7, 14.3, 14.7, 3, 3, 40),
 ("c12_gate", "nc_05", "北大門", 574, 128, 1.6, 263, 2.0, 10.3, 1, 3, 40),
 ("c13_hall2", "nd_27", "第二餐廳", 282, 119.5, 1.6, 180, 3.0, 17, 3, 9, 78),
 ("c15_hum2", "nc_49", "人社二館", 546.5, 361.0, 1.6, 138, 8.0, 10.5, 3, 11, 88),
 ("c16_hum2", "nc_53", "人社二館與花園", 488, 358, 1.6, 101, 7.0, 13, 1, 4, 58),
 ("c14_field", "aerial1", "操場", -155, 172, 95, 92, -21.8, 11.4, 0, 3, 53),
]
if __name__ == "__main__":
    houses = [(q["tags"].get("name", "?"), Polygon(q["points"])) for q in G.F if q["kind"] == "building" and len(q["points"]) > 3]
    houses = [(n, p if p.is_valid else p.buffer(0)) for n, p in houses]; out = []
    for n, photo, label, x, z, h, b, rise, hour, w, month, fov in C:
        if sys.argv[1:] and not any(n.startswith(a) for a in sys.argv[1:]): continue
        r = np.radians(b); d = np.array([np.sin(r), -np.cos(r)]); t = np.array([x, z]) + d * 40
        e = Point(x, -z); near = min(((p.distance(e), k) for k, p in houses), key=lambda v: v[0])
        rel = G.T[:, :2] - (x, z); along, side = rel @ d, np.abs(rel @ [-d[1], d[0]]); crown = 0.22 * G.T[:, 2]
        over = (np.hypot(*rel.T) < crown + 1.5); front = (along > 0) & (along < 25) & (side < crown + along * 0.25)
        lift = G.high(x, z) + h - G.high(*t)
        if h < 10: print(n, label, "| house", round(near[0], 1), near[1], "| in crown", int(over.sum()), "| trees in front", [(round(float(a)), round(float(s), 1), round(float(q))) for a, s, q in zip(along[front], side[front], G.T[front, 2])][:8])
        out.append(f"{n},{x},{h},{z},{t[0]:.1f},{lift + 40 * np.tan(np.radians(rise)):.1f},{t[1]:.1f},{hour},{w},{month},{fov}")
    G.Path(__file__).with_name("cams.txt").write_text(";".join(out), "utf-8"); print(";".join(out))
