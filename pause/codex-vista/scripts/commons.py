"""commons.py WORD... : search Wikimedia Commons for pictures; download thumbnails; make contact sheets. Reference only."""
import sys, json, requests, io, re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "scenery-reference/1.0 (generic client)"
API = "https://commons.wikimedia.org/w/api.php"
found = {}
for q in sys.argv[2:]:
    if q.startswith("cat:"):
        p = dict(action="query", format="json", generator="categorymembers", gcmtitle="Category:" + q[4:], gcmtype="file", gcmlimit=60, prop="imageinfo", iiprop="url|size", iiurlwidth=960)
    else:
        p = dict(action="query", format="json", generator="search", gsrsearch=q, gsrnamespace=6, gsrlimit=40, prop="imageinfo", iiprop="url|size", iiurlwidth=960)
    import time
    for wait in (0, 4, 12, 30):
        time.sleep(wait)
        r = S.get(API, params=p, timeout=30)
        if r.ok and r.text.startswith("{"): break
    r = r.json()
    for page in r.get("query", {}).get("pages", {}).values():
        ii = page.get("imageinfo", [{}])[0]
        if ii.get("thumburl") and re.search(r"\.(jpe?g|png)$", page["title"], re.I):
            found[page["title"]] = ii["thumburl"]
def get(item):
    t, u = item
    f = out / (re.sub(r"\W+", "_", t)[5:80] + ".jpg")
    if not f.exists():
        try:
            Image.open(io.BytesIO(S.get(u, timeout=60).content)).convert("RGB").save(f, quality=90)
        except Exception as e:
            return None
    return t, f
with ThreadPoolExecutor(3) as pool:
    shown = [x for x in pool.map(get, list(found.items())[:int(48)]) if x]
for i, (t, f) in enumerate(shown): print(i + 1, t, f.name)
for s in range(0, len(shown), 12):
    sheet = Image.new("RGB", (1920, 1080)); pen = ImageDraw.Draw(sheet)
    for i, (t, f) in enumerate(shown[s:s + 12]):
        im = Image.open(f); im.thumbnail((480, 360)); sheet.paste(im, (i % 4 * 480, i // 4 * 360))
        pen.rectangle((i % 4 * 480, i // 4 * 360, i % 4 * 480 + 40, i // 4 * 360 + 22), fill="black"); pen.text((i % 4 * 480 + 6, i // 4 * 360 + 4), str(s + i + 1), fill="white")
    sheet.save(out / f"_sheet{s // 12 + 1}.jpg", quality=88)
