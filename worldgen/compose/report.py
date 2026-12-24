"""One page that shows what a scene was made from, so a person can judge it."""

from __future__ import annotations

import base64
import html
import io
from pathlib import Path

from PIL import Image

from ..analysis.vision import GROUPS
from ..colour import encode

GROUP_NAMES = {"grass": "草", "rock": "岩石", "earth": "土", "sand": "沙", "tree": "樹", "plant": "植物", "water": "水", "mountain": "山", "sky": "天空"}
KIND_NAMES = {"herb": "草花", "grass": "禾草", "fern": "蕨類", "moss": "苔蘚", "conifer": "針葉樹", "tree_or_shrub": "闊葉樹或灌木", "heath": "杜鵑科灌木"}

STYLE = """
:root{color-scheme:light dark;--ink:#1d2420;--soft:#5c6760;--line:#d5dad4;--page:#f6f7f4}
@media(prefers-color-scheme:dark){:root{--ink:#e6eae5;--soft:#9ca89f;--line:#38413b;--page:#171b18}}
body{margin:0;background:var(--page);color:var(--ink);font:16px/1.6 "Microsoft JhengHei UI","Noto Sans TC",sans-serif}
main{max-width:1180px;margin:auto;padding:32px 20px 60px}h1{font-size:30px;margin:0}h2{font-size:20px;margin:40px 0 10px}
p{margin:4px 0;color:var(--soft)}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:7px 12px 7px 0;border-bottom:1px solid var(--line);vertical-align:middle}
th{font-weight:600;color:var(--soft);font-size:14px}.chip{display:inline-block;width:76px;height:30px;border-radius:4px;border:1px solid var(--line)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}figure{margin:0}figure img{width:100%;height:135px;object-fit:cover;border-radius:4px;display:block}
figcaption{font-size:13px;color:var(--soft);line-height:1.45;margin-top:4px;overflow-wrap:anywhere}figcaption b{color:var(--ink)}a{color:inherit}.maps{width:100%;border-radius:4px}
.dots span{display:inline-block;width:18px;height:18px;border-radius:50%;margin-right:3px;border:1px solid var(--line);vertical-align:middle}.wide{overflow-x:auto}
"""


def _picture(image: Image.Image, width: int, quality: int = 82) -> str:
    image = image.convert("RGB")
    image.thumbnail((width, width * 2))
    data = io.BytesIO()
    image.save(data, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(data.getvalue()).decode()


def _css(rgb) -> str:
    return "rgb({},{},{})".format(*encode(rgb))


def write(path: Path, scene: dict, photos: dict | None, plants: dict | None, map_image: Image.Image) -> None:
    text = lambda value: html.escape(str(value))
    rows = "".join(
        f"<tr><td><span class=chip style='background:{_css(m['rgb'])}'></span></td><td>{text(m['label'])}</td><td>{m['share']:.1%}</td>"
        f"<td>{m['satellite_pixels'] and '有' or '無'}</td><td>{m['photos']}</td><td>{m['confidence']}</td></tr>"
        for m in sorted(scene["ground"]["materials"], key=lambda m: -m["share"]) if m["share"] >= 0.0005)
    parts = [f"<!DOCTYPE html><html lang=zh-Hant><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{text(scene['name'])}：場景依據</title><style>{STYLE}</style><main>",
             f"<h1>{text(scene['name'])}</h1><p>{text(scene['label'])}（{scene['lat']:.4f}, {scene['lon']:.4f}）</p>",
             "<h2>資料來源</h2><table>" + "".join(f"<tr><th>{text(k)}</th><td>{text(v)}</td></tr>" for k, v in scene["evidence"].items()) + "</table>",
             f"<h2>地表分布</h2><p>左：地表顏色。右：材質分類。範圍約 4 × 4 公里，北方在上。</p><img class=maps alt='地表顏色與材質分類' src='{_picture(map_image, 1600, 85)}'>",
             f"<h2>地面顏色</h2><p>亮度取自衛星影像，色調再依照片調整。</p><div class=wide><table><tr><th>顏色<th>地面<th>占比<th>衛星依據<th>照片依據（張次）<th>信心</tr>{rows}</table></div>"]
    if plants and plants.get("plants"):
        names = "、".join(f"<i>{text(p['name'])}</i>（{KIND_NAMES.get(p['group'], p['group'])}，{p['records']} 筆）" for p in plants["plants"][:24])
        parts.append(f"<h2>附近的植物紀錄</h2><p>半徑 {plants['radius_km']:.0f} 公里內共 {plants['records']:,} 筆。筆數代表觀察者記下的次數，不等於數量多寡。</p><p>{names}</p>")
    if photos and photos["photos"]:
        def figure(p: dict) -> str:
            dots = "".join(f"<span title='{GROUP_NAMES.get(g, g)}' style='background:{_css(c)}'></span>" for g, c in p.get("groups", {}).items() if g in GROUPS)
            return (f"<figure><img loading=lazy alt='{text(p['title'])}' src='{_picture(Image.open(p['file']), 320)}'><figcaption><b>{text(p['reason'] or p['subject'])}</b> <span class=dots>{dots}</span><br>"
                    f"<a href='{text(p['page'])}'>{text(p['title'].removeprefix('File:'))}</a><br>{text(p['author'])}，{text(p['license'])}</figcaption></figure>")
        used, rest = [p for p in photos["photos"] if p["used"]], [p for p in photos["photos"] if not p["used"]]
        parts.append(f"<h2>採用的照片（{len(used)} 張）</h2><p>找到 {photos['found']} 張，看過 {photos['looked_at']} 張。圓點是從照片量到的顏色。</p><div class=grid>{''.join(map(figure, used))}</div>")
        if rest:
            parts.append(f"<h2>沒有採用的照片（{len(rest)} 張，列出 24 張）</h2><div class=grid>{''.join(map(figure, rest[:24]))}</div>")
    else:
        parts.append("<h2>照片</h2><p>這個地方找不到可用的照片，顏色來自衛星影像與氣候帶預設值。</p>")
    path.write_text("".join(parts) + "</main></html>", "utf-8")
