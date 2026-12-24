"""reference.py LAT,LON|SCENE [COUNT] [WORD ...]: real photographs of a place to compare with, nearest first.

Writes numbered contact sheets to shots/reference/ and prints for every picture its file, distance in metres, month, author and page.
WORD keeps only pictures whose title contains one of the words. They are for looking at; nothing of them goes into the game.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw

from worldgen.geo import LocalFrame
from worldgen.sources import photos

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    place, count, words = sys.argv[1], 24, []
    for word in sys.argv[2:]:
        if word.isdigit():
            count = int(word)
        else:
            words.append(word.lower())
    names = ()
    if "," in place:
        lat, lon = (float(v) for v in place.split(","))
    else:
        scene = json.loads((ROOT / "data" / "scenes" / place / "scene.json").read_text("utf-8"))
        lat, lon, names = scene["lat"], scene["lon"], (scene["name"],)
    found = [p for p in photos.search(LocalFrame(lat, lon), names) if not words or any(w in p["title"].lower() for w in words)]
    folder = ROOT / "shots" / "reference"
    folder.mkdir(parents=True, exist_ok=True)
    shown = []
    with ThreadPoolExecutor(4) as pool:
        paths = list(pool.map(photos.download, found[:count]))
    for photo, path in zip(found, paths):
        if path is not None:
            shown.append(path)
            print(len(shown), path, f"{photo['distance'] or 0:.0f} m", photo["month"], photo["author"], photo["title"], photo["page"], sep=" | ")
    for start in range(0, len(shown), 12):
        sheet = Image.new("RGB", (1920, 1080))
        pen = ImageDraw.Draw(sheet)
        for i, path in enumerate(shown[start:start + 12]):
            picture = Image.open(path).convert("RGB")
            picture.thumbnail((480, 360))
            sheet.paste(picture, (i % 4 * 480, i // 4 * 360))
            pen.rectangle((i % 4 * 480, i // 4 * 360, i % 4 * 480 + 40, i // 4 * 360 + 22), fill="black")
            pen.text((i % 4 * 480 + 6, i // 4 * 360 + 4), str(start + i + 1), fill="white")
        out = folder / f"{place.replace(',', '_')}{'_' + words[0] if words else ''}_{start // 12 + 1}.jpg"
        sheet.save(out, quality=88)
        print("sheet:", out)
